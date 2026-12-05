from django.db.models import Q
from django.utils.dateparse import parse_date
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .models import Patient, ScanAnalysis
from .serializers import PatientSerializer, ScanAnalysisSerializer, ScanUploadSerializer
from .xai_service import generate_gradcam_and_predict


def _extract_first_error(errors) -> str:
    if isinstance(errors, dict):
        for value in errors.values():
            return _extract_first_error(value)
    if isinstance(errors, list) and errors:
        return _extract_first_error(errors[0])
    return str(errors)


class ScanListCreateView(generics.ListCreateAPIView):
    serializer_class = ScanAnalysisSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = ScanAnalysis.objects.filter(user=self.request.user).select_related('patient')

        target_class = self.request.query_params.get('class')
        if target_class:
            queryset = queryset.filter(predicted_class__iexact=target_class)

        search_query = self.request.query_params.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(patient__identifier__icontains=search_query)
                | Q(patient__first_name__icontains=search_query)
                | Q(patient__last_name__icontains=search_query)
            )

        date_from = self.request.query_params.get('date_from')
        if date_from:
            parsed_from = parse_date(date_from)
            if parsed_from:
                queryset = queryset.filter(created_at__date__gte=parsed_from)

        date_to = self.request.query_params.get('date_to')
        if date_to:
            parsed_to = parse_date(date_to)
            if parsed_to:
                queryset = queryset.filter(created_at__date__lte=parsed_to)

        return queryset

    def create(self, request, *args, **kwargs):
        upload_serializer = ScanUploadSerializer(data=request.data)
        if not upload_serializer.is_valid():
            return Response(
                {"error": _extract_first_error(upload_serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated = upload_serializer.validated_data
        image_file = validated['image']
        existing_patient = validated['existing_patient']

        if existing_patient:
            updated = False
            if validated['first_name'] and not existing_patient.first_name:
                existing_patient.first_name = validated['first_name']
                updated = True
            if validated['last_name'] and not existing_patient.last_name:
                existing_patient.last_name = validated['last_name']
                updated = True
            if validated['age'] is not None and existing_patient.age is None:
                existing_patient.age = validated['age']
                updated = True
            if validated['gender'] and not existing_patient.gender:
                existing_patient.gender = validated['gender']
                updated = True
            if updated:
                existing_patient.save()
            patient = existing_patient
        else:
            patient = Patient.objects.create(
                identifier=validated['patient_identifier'],
                first_name=validated['first_name'],
                last_name=validated['last_name'],
                age=validated['age'],
                gender=validated['gender'],
            )

        analysis_result = generate_gradcam_and_predict(image_file)
        image_file.seek(0)

        scan = ScanAnalysis.objects.create(
            user=request.user,
            patient=patient,
            original_image=image_file,
            heatmap_image=analysis_result['heatmap_file'],
            predicted_class=analysis_result['prediction'],
            confidence_percent=analysis_result['confidence'],
            probabilities=analysis_result['probabilities'],
        )

        serializer = self.get_serializer(scan)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ScanDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = ScanAnalysisSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ScanAnalysis.objects.filter(user=self.request.user).select_related('patient')

    def perform_destroy(self, instance):
        patient = instance.patient
        if instance.original_image:
            instance.original_image.delete(save=False)
        if instance.heatmap_image:
            instance.heatmap_image.delete(save=False)
        instance.delete()

        if not patient.scans.exists():
            patient.delete()


class PatientListView(generics.ListAPIView):
    serializer_class = PatientSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Patient.objects.filter(scans__user=self.request.user).distinct()