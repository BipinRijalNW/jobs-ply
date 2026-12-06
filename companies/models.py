from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

MAX_LOGO_MB = 2


def validate_logo_size(file):
    if file.size > MAX_LOGO_MB * 1024 * 1024:
        raise ValidationError(f"Logo must be {MAX_LOGO_MB} MB or smaller.")


class Company(models.Model):
    class Size(models.TextChoices):
        STARTUP = "1-10", "1–10 employees"
        SMALL = "11-50", "11–50 employees"
        MEDIUM = "51-200", "51–200 employees"
        LARGE = "201-1000", "201–1,000 employees"
        ENTERPRISE = "1000+", "1,000+ employees"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company",
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    logo = models.ImageField(
        upload_to="company_logos/",
        blank=True,
        validators=[
            FileExtensionValidator(["png", "jpg", "jpeg", "webp"]),
            validate_logo_size,
        ],
    )
    website = models.URLField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    industry = models.CharField(max_length=80, blank=True)
    size = models.CharField(max_length=20, choices=Size.choices, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:120] or "company"
            slug = base
            counter = 2
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("company_detail", kwargs={"slug": self.slug})

    @property
    def initials(self):
        words = [word for word in self.name.split() if word and word[0].isalnum()]
        initials = "".join(word[0] for word in words[:2]).upper()
        return initials or "CO"

    def __str__(self):
        return self.name
