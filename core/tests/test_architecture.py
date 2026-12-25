from django.apps import apps
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import resolve, reverse


class ModularArchitectureTests(SimpleTestCase):
    def test_domain_models_have_single_feature_owner(self):
        expected = {
            "people": "applicants.Person",
            "applications": "applications.Application",
            "payments": "payments.Payment",
            "test_appointments": "examinations.TestAppointment",
            "licenses": "licensing.License",
            "license_classes": "licensing.LicenseClass",
        }
        models = [model for model in apps.get_models() if model._meta.db_table in expected]
        self.assertEqual(len(models), 6)
        self.assertEqual(
            {model._meta.db_table: model._meta.label for model in models}, expected
        )

    def test_feature_routes_preserved_and_owned_by_feature(self):
        expected = {
            "login": ("/login/", "accounts"),
            "employees": ("/employees/", "accounts"),
            "people": ("/people/", "applicants"),
            "applications": ("/applications/", "applications"),
            "payments": ("/payments/", "payments"),
            "schedule": ("/schedule/", "examinations"),
            "appointments": ("/appointments/", "examinations"),
            "classes": ("/classes/", "licensing"),
            "issuance": ("/issuance/", "licensing"),
            "dashboard": ("/dashboard/", "reports"),
            "reports": ("/reports/", "reports"),
        }
        for name, (path, feature) in expected.items():
            with self.subTest(route=name):
                self.assertEqual(reverse(name), path)
                self.assertEqual(resolve(path).func.__module__.split(".")[0], feature)

    def test_shared_static_assets_available(self):
        self.assertIsNotNone(finders.find("core/vendor/bootstrap.min.css"))
