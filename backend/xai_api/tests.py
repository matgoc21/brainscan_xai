import hashlib
import io
import os
import shutil
import tempfile
from datetime import timedelta

import numpy as np
from PIL import Image, ImageDraw
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Patient, ScanAnalysis


TEMP_MEDIA_ROOT = tempfile.mkdtemp(prefix="brainscan_test_media_")


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class BrainScanIntegrationTests(APITestCase):
    """
    Zestaw testów integracyjnych komunikacji klient-serwer (Rozdział 7.1)
    oraz determinizmu modułu XAI Layer Grad-CAM (WNF-7).
    """

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.doctor_a = User.objects.create_user(
            username="dr_kowalski",
            password="StrongPassword123!",
            email="kowalski@hospital.local",
        )
        self.doctor_b = User.objects.create_user(
            username="dr_nowak",
            password="AnotherPassword123!",
            email="nowak@hospital.local",
        )

    def _obtain_tokens(self, username: str, password: str):
        return self.client.post(
            "/api/token/",
            {"username": username, "password": password},
            format="json",
        )

    def _authenticate(self, username: str, password: str):
        response = self._obtain_tokens(username, password)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access = response.data["access"]
        refresh = response.data["refresh"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return access, refresh

    def _create_mri_image_bytes(
        self,
        size=(320, 240),
        fmt="PNG",
        lesion_offset=(0, 0),
    ) -> bytes:
        """Generuje deterministyczny, syntetyczny obraz przypominający przekrój MRI."""
        width, height = size
        img = Image.new("RGB", (width, height), color=(0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Zarys czaszki i miąższu mózgu
        margin_x, margin_y = int(width * 0.18), int(height * 0.14)
        draw.ellipse(
            (margin_x, margin_y, width - margin_x, height - margin_y),
            fill=(110, 110, 110),
            outline=(190, 190, 190),
            width=4,
        )
        # Symulowane ognisko hiperintensywne
        cx = width // 2 + lesion_offset[0]
        cy = height // 2 + lesion_offset[1]
        r = min(width, height) // 9
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 235, 235))

        buf = io.BytesIO()
        img.save(buf, format=fmt)
        return buf.getvalue()

    def _make_uploaded_image(
        self,
        filename="scan_mri.png",
        size=(320, 240),
        fmt="PNG",
        content_type="image/png",
        lesion_offset=(0, 0),
    ) -> SimpleUploadedFile:
        raw_bytes = self._create_mri_image_bytes(
            size=size,
            fmt=fmt,
            lesion_offset=lesion_offset,
        )
        return SimpleUploadedFile(filename, raw_bytes, content_type=content_type)

    # ------------------------------------------------------------------
    # T-01: Logowanie poprawne i błędne (WF-6)
    # ------------------------------------------------------------------
    def test_t01_login_success_and_failure(self):
        ok_resp = self._obtain_tokens("dr_kowalski", "StrongPassword123!")
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", ok_resp.data)
        self.assertIn("refresh", ok_resp.data)

        bad_resp = self._obtain_tokens("dr_kowalski", "ZleHaslo999!")
        self.assertEqual(bad_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    # ------------------------------------------------------------------
    # T-02: Odświeżanie i rotacja tokenów JWT z czarną listą (WF-6, WF-11)
    # ------------------------------------------------------------------
    def test_t02_token_refresh_and_rotation_blacklist(self):
        _, old_refresh = self._authenticate("dr_kowalski", "StrongPassword123!")

        refresh_resp = self.client.post(
            "/api/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_resp.data)
        self.assertIn("refresh", refresh_resp.data)
        self.assertNotEqual(refresh_resp.data["refresh"], old_refresh)

        # Ponowna próba użycia zrotowanego (unieważnionego) tokenu refresh
        reuse_resp = self.client.post(
            "/api/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(reuse_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    # ------------------------------------------------------------------
    # T-03: Wylogowanie z serwerowym unieważnieniem tokenu (WF-11)
    # ------------------------------------------------------------------
    def test_t03_logout_blacklists_refresh_token(self):
        _, refresh_token = self._authenticate("dr_kowalski", "StrongPassword123!")

        logout_resp = self.client.post(
            "/api/token/blacklist/",
            {"refresh": refresh_token},
            format="json",
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        # Próba odnowienia sesji unieważnionym tokenem po wylogowaniu
        refresh_after_logout = self.client.post(
            "/api/token/refresh/",
            {"refresh": refresh_token},
            format="json",
        )
        self.assertEqual(refresh_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

    # ------------------------------------------------------------------
    # T-04: Ochrona przed dostępem nieuwierzytelnionym (WF-10)
    # ------------------------------------------------------------------
    def test_t04_unauthenticated_access_rejected(self):
        self.client.credentials()  # brak nagłówka Authorization

        self.assertEqual(
            self.client.get("/api/scans/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post("/api/scans/", {}, format="multipart").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get("/api/patients/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Sfałszowany / niepoprawny token JWT
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid.jwt.token")
        self.assertEqual(
            self.client.get("/api/scans/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    # ------------------------------------------------------------------
    # T-05: Izolacja danych lekarzy i ochrona przed IDOR (WF-10)
    # ------------------------------------------------------------------
    def test_t05_doctor_data_isolation_idor_protection(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")
        create_resp = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-IDOR-001",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        scan_id = create_resp.data["id"]

        # Przełączenie na drugiego lekarza
        self._authenticate("dr_nowak", "AnotherPassword123!")

        list_resp = self.client.get("/api/scans/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 0)

        patients_resp = self.client.get("/api/patients/")
        self.assertEqual(patients_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(patients_resp.data), 0)

        # Próba bezpośredniego odczytu i usunięcia cudzego badania po ID -> 404 (brak enumeracji)
        self.assertEqual(
            self.client.get(f"/api/scans/{scan_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/scans/{scan_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertTrue(ScanAnalysis.objects.filter(pk=scan_id).exists())

    # ------------------------------------------------------------------
    # T-06: Przesłanie skanu z minimalnymi danymi (pseudonimizacja, WF-1–WF-5, WNF-5)
    # ------------------------------------------------------------------
    def test_t06_upload_valid_scan_minimal_patient_data(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")
        orig_size = (320, 240)

        resp = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PSEUDO-2026-01",
                "image": self._make_uploaded_image(size=orig_size),
            },
            format="multipart",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp["Content-Type"], "application/json")

        data = resp.data
        self.assertEqual(data["patient"]["identifier"], "PSEUDO-2026-01")
        self.assertEqual(data["patient"]["first_name"], "")
        self.assertIsNone(data["patient"]["age"])
        self.assertIn(data["predicted_class"], {"glioma", "meningioma", "notumor", "pituitary"})
        self.assertGreaterEqual(data["confidence_percent"], 0.0)
        self.assertLessEqual(data["confidence_percent"], 100.0)

        probs = data["probabilities"]
        self.assertEqual(set(probs.keys()), {"glioma", "meningioma", "notumor", "pituitary"})
        self.assertAlmostEqual(sum(probs.values()), 100.0, delta=0.1)

        # Weryfikacja plików na dysku oraz interpolacji mapy ciepła do rozdzielczości oryginału
        scan = ScanAnalysis.objects.get(pk=data["id"])
        self.assertTrue(os.path.exists(scan.original_image.path))
        self.assertTrue(os.path.exists(scan.heatmap_image.path))
        with Image.open(scan.heatmap_image.path) as heatmap_img:
            self.assertEqual(heatmap_img.format, "PNG")
            self.assertEqual(heatmap_img.size, orig_size)

    # ------------------------------------------------------------------
    # T-07: Walidacja plików uszkodzonych, nieobsługiwanych i > 15 MB
    # ------------------------------------------------------------------
    def test_t07_upload_invalid_corrupted_and_oversized_files(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")

        # Brak identyfikatora pacjenta
        resp_no_id = self.client.post(
            "/api/scans/",
            {"image": self._make_uploaded_image()},
            format="multipart",
        )
        self.assertEqual(resp_no_id.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", resp_no_id.data)

        # Brak pliku obrazu
        resp_no_file = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-ERR-01"},
            format="multipart",
        )
        self.assertEqual(resp_no_file.status_code, status.HTTP_400_BAD_REQUEST)

        # Uszkodzony plik tekstowy z rozszerzeniem .jpg
        fake_jpg = SimpleUploadedFile(
            "not_an_image.jpg",
            b"to nie jest plik obrazu MRI",
            content_type="image/jpeg",
        )
        resp_corrupt = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-ERR-02", "image": fake_jpg},
            format="multipart",
        )
        self.assertEqual(resp_corrupt.status_code, status.HTTP_400_BAD_REQUEST)

        # Nieobsługiwany format obrazu (GIF)
        gif_file = self._make_uploaded_image(
            filename="scan.gif",
            fmt="GIF",
            content_type="image/gif",
        )
        resp_gif = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-ERR-03", "image": gif_file},
            format="multipart",
        )
        self.assertEqual(resp_gif.status_code, status.HTTP_400_BAD_REQUEST)

        # Przekroczenie limitu 15 MB
        oversized_file = SimpleUploadedFile(
            "huge_scan.png",
            b"\x00" * (15 * 1024 * 1024 + 1),
            content_type="image/png",
        )
        resp_huge = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-ERR-04", "image": oversized_file},
            format="multipart",
        )
        self.assertEqual(resp_huge.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ScanAnalysis.objects.count(), 0)

    # ------------------------------------------------------------------
    # T-08: Walidacja demografii i spójność kartoteki pacjenta
    # ------------------------------------------------------------------
    def test_t08_patient_demographics_validation_and_conflicts(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")

        # Niepoprawny wiek (> 130)
        resp_bad_age = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DEMO-01",
                "age": "150",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(resp_bad_age.status_code, status.HTTP_400_BAD_REQUEST)

        # Niepoprawna płeć
        resp_bad_gender = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DEMO-01",
                "gender": "X",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(resp_bad_gender.status_code, status.HTTP_400_BAD_REQUEST)

        # Poprawna rejestracja pacjenta z pełnymi danymi
        resp_ok = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DEMO-01",
                "first_name": "Jan",
                "last_name": "Kowalski",
                "age": "54",
                "gender": "M",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)

        # Próba dodania skanu dla tego samego ID ze sprzeczną płcią i wiekiem
        resp_conflict = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DEMO-01",
                "age": "30",
                "gender": "K",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(resp_conflict.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Płeć w bazie: 'M'", resp_conflict.data["error"])

        # Ponowne badanie z pustymi polami opcjonalnymi powinno podpiąć się pod istniejącą kartotekę
        resp_reuse = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DEMO-01",
                "image": self._make_uploaded_image(),
            },
            format="multipart",
        )
        self.assertEqual(resp_reuse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Patient.objects.filter(identifier="PAT-DEMO-01").count(), 1)
        self.assertEqual(ScanAnalysis.objects.count(), 2)

    # ------------------------------------------------------------------
    # T-09: Sortowanie chronologiczne, wyszukiwanie i filtrowanie (WF-7, WF-8)
    # ------------------------------------------------------------------
    def test_t09_filtering_search_and_date_range(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")

        p1 = Patient.objects.create(
            identifier="PAT-ALPHA-10",
            first_name="Anna",
            last_name="Zielińska",
            age=42,
            gender="K",
        )
        p2 = Patient.objects.create(
            identifier="PAT-BETA-20",
            first_name="Marek",
            last_name="Wiśniewski",
            age=61,
            gender="M",
        )

        scan_old = ScanAnalysis.objects.create(
            user=self.doctor_a,
            patient=p1,
            original_image=self._make_uploaded_image("old.png"),
            predicted_class="glioma",
            confidence_percent=93.5,
            probabilities={"glioma": 93.5, "meningioma": 4.0, "notumor": 1.5, "pituitary": 1.0},
        )
        scan_new = ScanAnalysis.objects.create(
            user=self.doctor_a,
            patient=p2,
            original_image=self._make_uploaded_image("new.png"),
            predicted_class="pituitary",
            confidence_percent=97.2,
            probabilities={"glioma": 0.5, "meningioma": 1.3, "notumor": 1.0, "pituitary": 97.2},
        )

        # Ustawienie rozdzielnych dat dla weryfikacji sortowania i zakresu dat
        now = timezone.now()
        old_date = now - timedelta(days=10)
        ScanAnalysis.objects.filter(pk=scan_old.pk).update(created_at=old_date)
        ScanAnalysis.objects.filter(pk=scan_new.pk).update(created_at=now)

        # Chronologia malejąca (-created_at)
        all_resp = self.client.get("/api/scans/")
        self.assertEqual(all_resp.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in all_resp.data], [scan_new.id, scan_old.id])

        # Filtr po klasie
        cls_resp = self.client.get("/api/scans/?class=glioma")
        self.assertEqual([item["id"] for item in cls_resp.data], [scan_old.id])

        # Wyszukiwanie po nazwisku pacjenta
        search_resp = self.client.get("/api/scans/?search=Wiśniewski")
        self.assertEqual([item["id"] for item in search_resp.data], [scan_new.id])

        # Filtr po zakresie dat (tylko nowsze badanie)
        date_from = (now - timedelta(days=2)).strftime("%Y-%m-%d")
        date_to = now.strftime("%Y-%m-%d")
        date_resp = self.client.get(f"/api/scans/?date_from={date_from}&date_to={date_to}")
        self.assertEqual([item["id"] for item in date_resp.data], [scan_new.id])

    # ------------------------------------------------------------------
    # T-10: Usuwanie badania, plików z dysku i osieroconej kartoteki pacjenta
    # ------------------------------------------------------------------
    def test_t10_delete_scan_removes_files_and_orphan_patient(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")

        r1 = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-DEL-01", "image": self._make_uploaded_image("s1.png")},
            format="multipart",
        )
        r2 = self.client.post(
            "/api/scans/",
            {"patient_identifier": "PAT-DEL-01", "image": self._make_uploaded_image("s2.png")},
            format="multipart",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        scan1 = ScanAnalysis.objects.get(pk=r1.data["id"])
        scan2 = ScanAnalysis.objects.get(pk=r2.data["id"])
        s1_orig, s1_heat = scan1.original_image.path, scan1.heatmap_image.path
        s2_orig, s2_heat = scan2.original_image.path, scan2.heatmap_image.path

        # Usunięcie pierwszego z dwóch badań -> pliki znikają, pacjent pozostaje w bazie
        del1 = self.client.delete(f"/api/scans/{scan1.id}/")
        self.assertEqual(del1.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(os.path.exists(s1_orig))
        self.assertFalse(os.path.exists(s1_heat))
        self.assertTrue(Patient.objects.filter(identifier="PAT-DEL-01").exists())

        # Usunięcie ostatniego badania -> znikają pliki oraz pusta kartoteka pacjenta
        del2 = self.client.delete(f"/api/scans/{scan2.id}/")
        self.assertEqual(del2.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(os.path.exists(s2_orig))
        self.assertFalse(os.path.exists(s2_heat))
        self.assertFalse(Patient.objects.filter(identifier="PAT-DEL-01").exists())

    # ------------------------------------------------------------------
    # WNF-7: Determinizm wnioskowania i generowania mapy Layer Grad-CAM
    # ------------------------------------------------------------------
    def test_wnf7_xai_determinism(self):
        self._authenticate("dr_kowalski", "StrongPassword123!")
        fixed_bytes = self._create_mri_image_bytes(size=(256, 256), lesion_offset=(20, -15))

        r1 = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DET-01",
                "image": SimpleUploadedFile("det1.png", fixed_bytes, content_type="image/png"),
            },
            format="multipart",
        )
        r2 = self.client.post(
            "/api/scans/",
            {
                "patient_identifier": "PAT-DET-01",
                "image": SimpleUploadedFile("det2.png", fixed_bytes, content_type="image/png"),
            },
            format="multipart",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        # Identyczne predykcje i rozkłady prawdopodobieństw
        self.assertEqual(r1.data["predicted_class"], r2.data["predicted_class"])
        self.assertEqual(r1.data["confidence_percent"], r2.data["confidence_percent"])
        self.assertEqual(r1.data["probabilities"], r2.data["probabilities"])

        # Porównanie map ciepła binarnie (SHA-256) oraz piksel po pikselu (MAE = 0.0)
        scan1 = ScanAnalysis.objects.get(pk=r1.data["id"])
        scan2 = ScanAnalysis.objects.get(pk=r2.data["id"])

        with open(scan1.heatmap_image.path, "rb") as f1, open(scan2.heatmap_image.path, "rb") as f2:
            hash1 = hashlib.sha256(f1.read()).hexdigest()
            hash2 = hashlib.sha256(f2.read()).hexdigest()
        self.assertEqual(hash1, hash2)

        arr1 = np.asarray(Image.open(scan1.heatmap_image.path), dtype=np.float32)
        arr2 = np.asarray(Image.open(scan2.heatmap_image.path), dtype=np.float32)
        mae = float(np.mean(np.abs(arr1 - arr2)))
        self.assertEqual(mae, 0.0)
