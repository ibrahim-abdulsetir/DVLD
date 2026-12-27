import os

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    import django

    django.setup()

    if not os.environ.get("DVLD_DEMO_PASSWORD", "").strip():
        raise SystemExit(
            "Set DVLD_DEMO_PASSWORD in your local .env "
            "to run this seed non-interactively."
        )

    from django.core.management import call_command

    call_command("seed_demo")
