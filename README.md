# Timeclock

A simple web application for tracking employee time. Employees clock in and out from their browser,
record which jobs they worked on during each shift, and sign off on timesheets for each pay period.
Administrators manage employees, jobs and shifts, and pull hour, overtime, job and mileage reports.

It is a Django app backed by PostgreSQL. The management grids use
[chucho](https://github.com/visgence/django-chucho), a Knockout/jQuery CRUD library included as a git submodule.

## Features

### Clocking in and out

- The main page (`/timeclock/`) shows a single **Clock In** or **Clock Out** button, depending on the
  employee's current state, along with their regular and overtime hours for the current week.
- Clocking in opens a new shift. Clocking out closes it, computes its length in hours, and takes the
  employee to the shift summary page.
- An employee can have only one open shift at a time.

### Shift summaries (jobs, mileage, notes)

When jobs are enabled (the default), each completed shift is broken down into one or more **shift summaries**.
Each summary records:

- the job worked on
- the time spent on that job
- miles driven (optional)
- a free-text note

Shifts that have not been summarized yet are listed in a warning banner on the employee's main page, with links to
fill them in. Administrators can also look up missing summaries for all employees over a date range
(**Management → Missing Shifts**).

If jobs are disabled (see [Disable Jobs](#disable-jobs)), clocking out automatically creates a single summary
for the whole shift under the default job.

### Hours and overtime

- **View Hours** takes a date range and an employee, and shows a day-by-day breakdown of every shift.
  Regular employees can only see their own hours. Administrators can choose any employee.
- Hours are grouped into Monday–Sunday work weeks. Time beyond **40 hours in a week** counts as overtime,
  paid at 1.5× the employee's hourly rate.
- The report shows regular hours, overtime hours and estimated pay for the period.

### Timesheets

- A timesheet covers one employee for one pay period. It captures every completed shift in that range
  and the employee's hourly rate at the time it was created.
- An employee cannot have two timesheets that overlap the same period.
- Employees review their timesheets and **sign** them. A signature is a hash of the timesheet's period and
  shifts, stored with the date it was signed, so later edits to those shifts can be detected. Employees can
  sign only their own timesheets, and a timesheet can be signed only once.
- Administrators create timesheets and can see recent timesheets for all employees.

### Reports and export

- **Jobs Breakdown** (when jobs are enabled): hours per job per employee over a date range.
- **Time Export**: a CSV of shift summaries over a date range, with clock-in and clock-out times,
  employee, job, hours, miles and notes. Administrators get every active employee. Other users get only their own.
- If you give only a start date or only an end date, the range expands to cover that Monday–Sunday week.
  If you give neither, the current week is used.

### Management (administrators)

From the **Management** section of the main page:

| Page | Who | What |
| --- | --- | --- |
| Employees | Admins | Add and edit employees: name, username, password, hire date, hourly rate or salary, admin and active flags, display color |
| Jobs | Admins, jobs enabled | Add and edit jobs: name, description, billable rate, budget, active flag |
| Shifts | Everyone | View and correct shifts on a timeline and in a list. Admins see everyone's shifts. Employees see their own |
| Timesheets | Everyone | Create (admins), view and sign timesheets |
| Missing Shifts | Admins, jobs enabled | Find shifts with no summary in a date range |

Deleting a shift only marks it as deleted, so it disappears from reports but the record is kept.

### Accounts and sessions

- Every page except the login page requires a signed-in, active employee. Users who have been deactivated
  are refused access.
- Sessions expire after 8 hours (`SESSION_TIMEOUT` in `settings.py`).
- Users can change their own password from the link in the page header.

### Time zones

Times are stored in UTC. The server works out days and work weeks in `TIME_ZONE` from `settings.py`
(`America/Denver` by default). The browser then displays each time in the viewer's own local time zone.

## Dependencies

docker, nodejs
OPTIONAL - podman and podman-compose
All other dependencies will be handled within the docker file.

## Setup (docker compose OR podman-compose)

Clone repo  
`git clone https://github.com/visgence/timeclock`
Submodule chucho  
`git submodule init`  
`git submodule update`

copy `.env-template` to `.env` and edit with passwords

run `docker compose build` and `docker compose up` from base directory
OR
run `podman-compose build` and `podman-compose up` from base directory

To load fixtures (users, jobs, etc.):

- Connect to the running timeclock container (`podman exec -ti timeclock-timeclock-server-1 /bin/bash` or `docker exec -ti timeclock-timeclock-server-1 /bin/bash`)
- `cd time_system/time_system`
- `python ./manage.py setup`

go to `localhost:8000` in browser

You can log in with username: `admin`, password: `password`

## Reset database

run `docker compose down`
run `docker volume rm timeclock_pgdata`

## Disable Jobs

In `settings.py` set `ENABLE_JOBS` to `False`  
Running `python manage.py setup` will set up the required default job

## Custom Branding

Replace `time_system/clocker/static/images/logo.png` with your png logo file

## Management commands

Run these from `time_system/` with `python manage.py <command>`:

| Command | Purpose |
| --- | --- |
| `setup` | Runs migrations and loads the admin user. If jobs are disabled, also loads the default job. If jobs are enabled, offers to load sample jobs and shifts |
| `mileage_report --start YYYY-MM-DD --end YYYY-MM-DD [--timezone TZ] [--rate R] [--all]` | Miles driven per employee over a date range. With `--rate`, also shows miles × rate. With `--all`, lists employees who drove no miles too |
| `clean` | Removes `.pyc` files |
| `shellPlus` | A Django shell that loads all models automatically |
