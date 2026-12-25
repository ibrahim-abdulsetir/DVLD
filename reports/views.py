from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.roles import ADMIN, role_required

from .forms import ReportForm
from .pdf import report_pdf
from .selectors import dashboard_data, report_rows


@role_required(ADMIN)
@require_GET
def dashboard(request):
    context = dashboard_data()
    return render(
        request, "reports/dashboard.html", {"title": "Admin Dashboard", **context}
    )


@role_required(ADMIN)
@require_GET
def reports(request):
    today = timezone.localdate()
    data = (
        request.GET
        if request.GET
        else {
            "report_type": "class_summary",
            "start": today.replace(day=1),
            "end": today,
        }
    )
    form = ReportForm(data)
    rows = []
    totals = None
    start = None
    end = None
    if form.is_valid():
        start, end = form.cleaned_data["start"], form.cleaned_data["end"]
        rows, totals = report_rows(start, end)
        if request.GET.get("export") == "pdf":
            content = report_pdf(start, end, rows, totals)
            response = HttpResponse(content, content_type="application/pdf")
            response["Content-Disposition"] = (
                'attachment; filename="DVLD_Applications_Report.pdf"'
            )
            return response
    elif request.GET.get("export") == "pdf":
        return HttpResponse("Invalid report dates.", status=400)
    return render(
        request,
        "reports/reports.html",
        {
            "title": "Reports",
            "form": form,
            "rows": rows,
            "totals": totals,
            "start": start,
            "end": end,
        },
    )
