import logging
from datetime import date, timedelta

from clocker.models import Employee
from clocker.views.timesheet import get_pay_period
from django.shortcuts import render
from django.utils import timezone
from find_missing import findMissing
from settings import ENABLE_JOBS

logger = logging.getLogger(__name__)

def mainPage(request):

    employee = request.user
    employees = [employee]
    if employee.is_superuser:
        employees = Employee.objects.filter(is_active=True)

    status = employee.isClockedIn()
    recent_shift = employee.getCurrentShift()

    time_stamp = None
    message = "It appears that you have never clocked in before.\
                Please clock in to start using Timeclock!"

    if recent_shift is not None:
        time_stamp = recent_shift.time_in

        message = "You are clocked in. You clocked in at "
    if recent_shift is not None and not status:
        message = "You are clocked out. You last clocked out at "
        time_stamp = recent_shift.time_out

    today = timezone.localdate()
    start_week = today - timedelta(today.weekday())
    end_week = start_week + timedelta(7)
    
    period_data = get_pay_period(
        start_week.strftime("%Y-%m-%d"),
        end_week.strftime("%Y-%m-%d"),
        employee.username,
    )

    missing_shifts = []
    if ENABLE_JOBS:
        for i in findMissing():
            if employee.toDict()["id"] == i.toDict()["employee"]["id"]:
                missing_shifts.append(
                    {"link": i.toDict()["id"], "date": i.time_out}
                )

    context = {
        "employee": employee,
        "employees": employees,
        "status": status,
        "message": message,
        "timeStamp": time_stamp,
        "start_week": date.strftime(start_week, "%Y-%m-%d"),
        "today": date.strftime(today, "%Y-%m-%d"),
        "weekly_regular": period_data["pay_period"]["period_regular"],
        "weekly_overtime": period_data["pay_period"]["period_overtime"],
        "missing_shifts": missing_shifts,
        "enable_jobs": ENABLE_JOBS,
        "error_message": period_data["error_message"],
    }

    return render(request, "mainPage.html", context)
