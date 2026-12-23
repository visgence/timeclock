# Django imports
import logging

import check_db

# Local imports
from clocker.models import Employee, Shift, Timesheet
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import render
from django.views.generic.base import View

logger = logging.getLogger(__name__)

# System imports
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal

from clocker.time_utils import from_timestamp, local_datetime
from django.db.models import Q
from django.utils import timezone

try:
    import simplejson as json
except ImportError:
    import json


class TimesheetsView(View):
    returnData = {"errors": []}

    def get(self, request):
        logger.debug(json.dumps(request.GET, indent=4))

        accept = request.META["HTTP_ACCEPT"]
        user = request.user

        if "application/json" in accept:
            timesheets = [t.toDict() for t in Timesheet.objects.get_viewable(user)]
            return HttpResponse(
                json.dumps({"timesheetList": timesheets}),
                content_type="application/json",
            )

        # break the data into pages
        elif "page" in request.GET and "per_page" in request.GET:
            employees = Employee.objects.get_viewable(user)
            employees = employees.filter(is_active=True)
            timesheets = []
            query = Q()
            for employee in employees:
                query = query | Q(employee=employee)
            timesheets = Timesheet.objects.filter(query).order_by("-start")
            paginator = Paginator(timesheets, request.GET["per_page"])
            try:
                timesheets = paginator.page(request.GET["page"])
            except Exception as pagenotaninteger:
                logger.debug(pagenotaninteger)
                shifts = paginator.page(1)
            except Exception as emptypage:
                logger.debug(emptypage)
                shifts = paginator.page(paginator.num_pages)

            self.returnData.update(
                {
                    "timesheets": [s.toDict() for s in timesheets],
                    "totalPages": paginator.num_pages,
                    "page": timesheets.number,
                }
            )
            # else:
            #     self.returnData['timesheets'] = [s.toDict() for s in timesheets]

            return HttpResponse(
                json.dumps(self.returnData, indent=4), content_type="application/json"
            )

        employees = Employee.objects.get_viewable(user)
        employees = employees.filter(is_active=True)
        context = {"employees": json.dumps([e.toDict() for e in employees])}
        return render(request, "manageTimesheets.html", context)

    def post(self, request):
        user = request.user

        if not user.is_superuser:
            return HttpResponseForbidden(
                json.dumps("Permissions Denied."), content_type="application/json"
            )

        try:
            params = json.loads(request.read())
        except (ValueError, AssertionError) as e:
            error = "Invalid data: " + str(e)
            return HttpResponseBadRequest(
                json.dumps(error), content_type="application/json"
            )

        empId = params["employee"]
        if empId == -1:
            paramsList = []
            for emp in Employee.objects.filter(is_active=True):
                paramsList.append(
                    {
                        "start": params.get("start", None),
                        "end": params.get("end", None),
                        "employee": emp,
                        "hourly_rate": emp.hourly_rate,
                    }
                )

            try:
                timesheets = Timesheet.objects.create_timesheets(paramsList, user)
            except ValidationError as e:
                errors = [{x: y} for x, y in e.message_dict.items()]
                return HttpResponseBadRequest(
                    json.dumps(errors), content_type="application/json"
                )
            except AssertionError as e:
                return HttpResponseBadRequest(str(e), content_type="application/json")

            return HttpResponse(
                json.dumps([ts.toDict() for ts in timesheets], indent=4),
                content_type="application/json",
            )
        else:
            try:
                employee = Employee.objects.get(id=empId)
                params["employee"] = employee
                params["hourly_rate"] = employee.hourly_rate
            except Employee.DoesNotExist:
                return HttpResponseBadRequest(
                    json.dumps("Employee %s does not exist" % str(params["employee"])),
                    content_type="application/json",
                )

            try:
                timesheet = Timesheet.objects.create_timesheet(params, user)
            except ValidationError as e:
                errors = [{x: y} for x, y in e.message_dict.items()]
                return HttpResponseBadRequest(
                    json.dumps(errors), content_type="application/json"
                )
            except AssertionError as e:
                return HttpResponseBadRequest(str(e), content_type="application/json")

            return HttpResponse(
                json.dumps(timesheet.toDict(), indent=4),
                content_type="application/json",
            )


class TimesheetView(View):

    def get(self, request, timesheet_id):

        # accept = request.META['HTTP_ACCEPT']
        # user = request.user

        try:
            timesheet = Timesheet.objects.get(id=timesheet_id)
        except Timesheet.DoesNotExist:
            return HttpResponseBadRequest(
                json.dumps("Timesheet %s does not exist" % str(timesheet_id)),
                content_type="application/json",
            )

        # if 'application/json' in accept:
        #     return HttpResponse(json.dumps({'timesheetList': timesheets}), content_type="application/json")

        check_db.main()
        start = from_timestamp(timesheet.start).date()
        end = from_timestamp(timesheet.end).date()
        empUsername = timesheet.employee.username

        pay_data = get_pay_period(
            str(start), str(end), empUsername, timesheet.hourly_rate
        )
        return render(request, "timesheetPayData.html", pay_data)

    def put(self, request, timesheet_id):
        user = request.user

        try:
            params = json.loads(request.read())
        except (ValueError, AssertionError) as e:
            error = "Invalid data: " + str(e)
            return HttpResponseBadRequest(
                json.dumps(error), content_type="application/json"
            )

        try:
            timesheet = Timesheet.objects.get(id=timesheet_id)
        except Timesheet.DoesNotExist:
            return HttpResponseBadRequest(
                json.dumps("Timesheet %s does not exist" % str(params["employee"])),
                content_type="application/json",
            )

        try:
            timesheet.sign(user)
        except AssertionError as e:
            return HttpResponseBadRequest(
                json.dumps("Problem signing timesheet: %s" % str(e)),
                content_type="application/json",
            )

        return HttpResponse(
            json.dumps(timesheet.toDict(), indent=4), content_type="application/json"
        )


def total_hours(request):

    check_db.main()

    start_time = request.POST.get("from")
    end_time = request.POST.get("to")
    user_name = request.POST.get("user_name")

    pay_data = get_pay_period(start_time, end_time, user_name)
    return render(request, "total_hours.html", pay_data)


def get_pay_period(start_time, end_time, user_name, hourly_rate=None):

    employee = Employee.objects.get(username=user_name)
    if not isinstance(hourly_rate, Decimal):
        hourly_rate = employee.hourly_rate

    overtime_rate = hourly_rate + (hourly_rate / Decimal(2.0))
    logger.debug(overtime_rate)
    # make sure we have actual date ranges coming in
    if start_time == "" or end_time == "":
        start_time = timezone.localdate().strftime("%Y-%m-%d")
        end_time = start_time

    start_date = local_datetime(start_time, "%Y-%m-%d")
    end_date = local_datetime(end_time + " 23:59:59", "%Y-%m-%d %H:%M:%S")

    # Get weekly period for our start and end range
    period_range = get_week_range(start_date, end_date)
    period_begin = period_range["begin"]
    period_end = period_range["end"]
    week_begin = date(period_begin.year, period_begin.month, period_begin.day)
    week_end = week_begin + timedelta(days=6)

    pay_period = {
        "weekly_info": [],
        "period_total": Decimal(0.0),
        "period_adjusted": Decimal(0.0),
        "period_overtime": Decimal(0.0),
        "period_regular": Decimal(0.0),
    }

    weekDefaults = {
        "weekly_total": Decimal(0.0),
        "weekly_adjusted": Decimal(0.0),
        "weekly_regular_hours": Decimal(0.0),
        "weekly_overtime": Decimal(0.0),
        "days": [],
    }

    # iterate through our date-range
    day_count = (period_end - period_begin).days + 1
    week = deepcopy(weekDefaults)
    week["week_start"] = week_begin
    week["week_end"] = week_end

    error_message = None

    for single_date in [
        d
        for d in (period_begin + timedelta(n) for n in range(day_count))
        if d <= end_date
    ]:

        try:
            single_date = date(single_date.year, single_date.month, single_date.day)
            daily_info = get_daily_hours(single_date, start_date, end_date, user_name)

            # If we just now will breach 40 hours seperate the hours leading up to 40 and the hours past 40 accordingly
            if week["weekly_total"] < Decimal(40.0) and week[
                "weekly_total"
            ] + daily_info["daily_adjusted"] >= Decimal(40.0):
                adjusted = Decimal(40.0) - week["weekly_total"]
                week["weekly_regular_hours"] += adjusted
                pay_period["period_regular"] += adjusted

                overtime = (
                    week["weekly_total"] + daily_info["daily_adjusted"]
                ) - Decimal(40.0)
                week["weekly_overtime"] += overtime
                pay_period["period_overtime"] += overtime
            # If we're already in overtime just store it.
            elif week["weekly_total"] >= Decimal(40.0):
                week["weekly_overtime"] += daily_info["daily_adjusted"]
                pay_period["period_overtime"] += daily_info["daily_adjusted"]
            else:
                week["weekly_regular_hours"] += daily_info["daily_adjusted"]
                pay_period["period_regular"] += daily_info["daily_adjusted"]

            week["weekly_total"] += daily_info["daily_total"]
            week["days"].append(daily_info)
            pay_period["period_total"] += daily_info["daily_total"]

            if single_date >= week_end or single_date >= end_date.date():
                pay_period["weekly_info"].append(week)
                week_begin = week_end + timedelta(days=1)
                week_end = week_begin + timedelta(days=6)
                week = deepcopy(weekDefaults)
                week["week_start"] = week_begin
                week["week_end"] = week_end
        except Exception as e:
            logger.error(e)
            error_message = str(e)

    pay_period["period_adjusted"] = (
        pay_period["period_adjusted"] - pay_period["period_overtime"]
    )

    pay_period["total_regular"] = (pay_period["period_regular"] * hourly_rate).quantize(
        Decimal("1.00")
    )
    pay_period["total_overtime"] = (
        pay_period["period_overtime"] * overtime_rate
    ).quantize(Decimal("1.00"))
    total = (
        Decimal(pay_period["total_overtime"]) + Decimal(pay_period["total_regular"])
    ).quantize(Decimal("1.00"))

    return {
        "pay_period": pay_period,
        "period_begin": start_time,
        "period_end": end_time,
        "employee": employee,
        "overtime_rate": overtime_rate,
        "hourly_rate": hourly_rate,
        "total": total,
        "error_message": error_message,
    }


def get_week_range(begin_date, end_date):

    new_begin = begin_date - timedelta(days=begin_date.weekday())
    new_end = end_date + timedelta(days=(6 - end_date.weekday()))
    return {"begin": new_begin, "end": new_end}


def get_daily_hours(date, start, end, user_name):
    """
    Gets the total hours and minutes worked for a given date.

    Paremeters:
        date      = The date we are calculating hours for
        user_name = The employee that we are calculating hours for

    Returns:
        A dictionary with the following keys:
            time_info   = A list with the calculated daily hours for a specific date: [date, hours:minutes]
            daily_total = The total number of seconds for the day worked
    """

    daily_total = Decimal(0.0)
    adjusted_time = Decimal(0.0)
    daily_info = None
    shift_info = []

    # find all clock in-outs for this day
    shifts = (
        Shift.objects.filter(employee__username=user_name)
        .filter(time_in__year=date.year)
        .filter(time_in__month=date.month)
        .filter(time_in__day=date.day)
        .exclude(time_in=None)
        .exclude(time_out=None)
        .order_by("time_in")
    )

    # No shifts for this day so 00 hours and minutes
    if not shifts:
        daily_info = {
            "date": date,
            "shifts": shift_info,
            "daily_total": Decimal(0.0),
            "daily_adjusted": Decimal(0.0),
        }
    else:
        for shift in shifts:
            time_in = shift.time_in
            time_out = shift.time_out

            hours = shift.hours

            if time_in >= start and time_out <= end:
                shift_info.append(
                    {
                        "in": time_in,
                        "out": time_out,
                        "total": hours,
                        "display_flag": "True",
                    }
                )
                adjusted_time += hours
            else:
                shift_info.append(
                    {
                        "in": time_in,
                        "out": time_out,
                        "total": hours,
                        "display_flag": "False",
                    }
                )

            daily_total += hours
            if daily_total > Decimal(24.0):
                raise Exception(
                    "A daily total is greater than 24 hours on the date "
                    + str(date.month)
                    + "-"
                    + str(date.day)
                    + "-"
                    + str(date.year)
                )

        if date >= start.date() and date <= end.date():
            daily_info = {
                "date": date,
                "shifts": shift_info,
                "daily_total": daily_total,
                "daily_adjusted": adjusted_time,
                "display_flag": "True",
            }
        else:
            daily_info = {
                "date": date,
                "shifts": shift_info,
                "daily_total": daily_total,
                "daily_adjusted": adjusted_time,
                "display_flag": "False",
            }

    return daily_info
