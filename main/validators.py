from django.core.exceptions import ValidationError


def validate_file_extension(file, allowed_extensions):
    if not file.name.split('.')[-1] in allowed_extensions:
        raise ValidationError(f"Invalid file format. Allowed formats: {', '.join(allowed_extensions)}")
