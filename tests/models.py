from django.db import models


class Person(models.Model):
    first_name = models.CharField(max_length=100, verbose_name="first name")
    last_name = models.CharField(max_length=100, verbose_name="last name")
    email = models.EmailField(verbose_name="email address")
    age = models.IntegerField(null=True, blank=True, verbose_name="age")

    class Meta:
        app_label = "tests"

    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Address(models.Model):
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="addresses")
    city = models.CharField(max_length=100, verbose_name="city")

    class Meta:
        app_label = "tests"
