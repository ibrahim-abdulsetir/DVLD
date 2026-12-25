from django.db import models


class Person(models.Model):
    person_id = models.AutoField(primary_key=True)
    national_id = models.CharField(max_length=11, unique=True)
    full_name = models.CharField(max_length=100)
    birth_date = models.DateField()

    class Meta:
        db_table = "people"
        ordering = ["full_name", "person_id"]

    def __str__(self):
        return f"{self.full_name} (#{self.pk})"

    @property
    def masked_id(self):
        return "••••••• " + self.national_id[-4:]
