from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, ProgrammingError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse


def edit_form(
    request,
    form,
    title,
    back,
    save=None,
    success="Saved successfully.",
    redirect_to=None,
    class_form=False,
):
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                obj = save(form) if save else form.save()
        except ValidationError as error:
            form.add_error(None, error)
        except (IntegrityError, ProgrammingError) as e:
            if (
                isinstance(e, ProgrammingError)
                and getattr(e.__cause__, "sqlstate", None) != "P0001"
            ):
                raise
            form.add_error(
                None, "The database rejected the change. Check the input and try again."
            )
        else:
            messages.success(request, success)
            return redirect(redirect_to(obj) if redirect_to else back)
    return render(
        request,
        "core/form.html",
        {
            "title": title,
            "form": form,
            "back": reverse(back),
            "class_form": class_form,
        },
    )
