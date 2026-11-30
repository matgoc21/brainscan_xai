# from rest_framework import serializers
# from .models import ScanAnalysis, Patient
# class MRIUploadSerializer(serializers.Serializer):
#     image = serializers.ImageField()

# class PatientSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Patient
#         fields = ['id', 'identifier', 'first_name', 'last_name', 'age', 'gender']

# class ScanAnalysisSerializer(serializers.ModelSerializer):

#     patient = PatientSerializer(read_only=True)
#     class Meta:
#         model = ScanAnalysis
#         fields = ['id', 
#                 'patient',
#                 'original_image', 
#                 'heatmap_image', 
#                 'predicted_class',
#                 'confidence_percent',
#                 'probabilities',
#                 'created_at',
#                 ]
#         read_only_fields = ['id','predicted_class', 'confidence_percent', 'probabilities', 'created_at', 'heatmap_image']
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from .models import Patient, ScanAnalysis

MAX_UPLOAD_SIZE_MB = 15
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG'}


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = ['id', 'identifier', 'first_name', 'last_name', 'age', 'gender']


class ScanAnalysisSerializer(serializers.ModelSerializer):
    patient = PatientSerializer(read_only=True)

    class Meta:
        model = ScanAnalysis
        fields = [
            'id',
            'patient',
            'original_image',
            'heatmap_image',
            'predicted_class',
            'confidence_percent',
            'probabilities',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'predicted_class',
            'confidence_percent',
            'probabilities',
            'created_at',
            'heatmap_image',
        ]


class ScanUploadSerializer(serializers.Serializer):
    patient_identifier = serializers.CharField(
        max_length=100,
        error_messages={
            'required': "Podanie ID pacjenta jest wymagane.",
            'blank': "Podanie ID pacjenta jest wymagane.",
        },
    )
    image = serializers.FileField(
        error_messages={
            'required': "Brak pliku o kluczu 'image' w żądaniu.",
            'empty': "Przesłany plik obrazu jest pusty.",
        }
    )
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    gender = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    age = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_patient_identifier(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Podanie ID pacjenta jest wymagane.")
        return cleaned

    def validate_image(self, image_file):
        if image_file.size > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise serializers.ValidationError(
                f"Plik jest za duży. Maksymalny rozmiar to {MAX_UPLOAD_SIZE_MB} MB."
            )

        try:
            with Image.open(image_file) as img:
                img_format = img.format
                img.verify()
        except (UnidentifiedImageError, Exception):
            raise serializers.ValidationError(
                "Przesłany plik nie jest prawidłowym obrazem. Wymagany format pliku to .jpg lub .png."
            )

        if img_format not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError(
                "Nieobsługiwany format obrazu. Wymagany format pliku to .jpg lub .png."
            )

        image_file.seek(0)
        return image_file

    def validate_age(self, value):
        raw_age = value.strip()
        if not raw_age:
            return None
        if not raw_age.isdigit() or not (0 <= int(raw_age) <= 130):
            raise serializers.ValidationError(
                "Wiek pacjenta musi być liczbą całkowitą z przedziału od 0 do 130."
            )
        return int(raw_age)

    def validate_gender(self, value):
        cleaned = value.strip().upper()
        if cleaned and cleaned not in {'M', 'K', 'INNE'}:
            raise serializers.ValidationError(
                "Płeć powinna mieć wartość 'M', 'K' lub 'INNE'."
            )
        return cleaned

    def validate(self, attrs):
        attrs['first_name'] = attrs.get('first_name', '').strip()
        attrs['last_name'] = attrs.get('last_name', '').strip()

        patient_id = attrs['patient_identifier']
        existing_patient = Patient.objects.filter(identifier=patient_id).first()

        if existing_patient:
            conflicts = []
            first_name = attrs['first_name']
            last_name = attrs['last_name']
            age = attrs['age']
            gender = attrs['gender']

            if first_name and existing_patient.first_name and first_name.lower() != existing_patient.first_name.lower():
                conflicts.append(f"Imię w bazie: '{existing_patient.first_name}'")
            if last_name and existing_patient.last_name and last_name.lower() != existing_patient.last_name.lower():
                conflicts.append(f"Nazwisko w bazie: '{existing_patient.last_name}'")
            if age is not None and existing_patient.age is not None and age != existing_patient.age:
                conflicts.append(f"Wiek w bazie: '{existing_patient.age}'")
            if gender and existing_patient.gender and gender != existing_patient.gender:
                conflicts.append(f"Płeć w bazie: '{existing_patient.gender}'")

            if conflicts:
                conflict_str = ", ".join(conflicts)
                raise serializers.ValidationError(
                    f"Pacjent o ID '{patient_id}' już istnieje w bazie danych z innymi danymi. "
                    f"Niezgodne pola: {conflict_str}. "
                    f"Popraw ID pacjenta lub pozostaw pola danych puste, aby przypisać skan do istniejącego pacjenta."
                )

        attrs['existing_patient'] = existing_patient
        return attrs