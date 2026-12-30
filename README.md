# HireDesk | Job Portal & Recruitment Management System
JBAS internship • Team 3 • Flask, SQLite, HTML, CSS and vanilla JavaScript

## Start here
Extract the entire ZIP into a writable folder. Install Python 3.11–3.13 with pip. The first setup needs internet for Flask. On Windows double-click Start.bat. Keep the terminal running and open http://127.0.0.1:8003 in Chrome or Edge. Stop with Ctrl+C.

For manual installation on macOS or Linux, open a terminal in the extracted project folder and run:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python app.py

On Windows Command Prompt use py -3 for the first command and .venv\Scripts\activate.bat for the second. If port 8003 is occupied change the port in the last line of app.py and in the browser address.

## Five-minute walkthrough
Use the demo buttons or sign in with password Team3Demo! and the email below. Use one account at a time. Tabs in the same browser profile share sign-in state.

1. Recruiter (recruiter@demo.test) — post a new role or edit one of the four seeded openings. Sign out.
2. Candidate (candidate@demo.test) — search for Python Intern, filter On-site, click Apply now, select SampleResume.pdf from this folder and add a cover note. Save. Check Applications and sign out.
3. Recruiter — open Applications, download the fictional résumé and click Review. Save Shortlisted. Review again, select Interview and enter tomorrow's date, time in India and venue. Save.
4. Candidate — confirm the appointment under Applications. Updates appear after sign-in or Refresh. No emails or calendar invitations are sent.
5. Recruiter — record Hired or Rejected. Close the job to stop new submissions. Decisions can be corrected. Changing away from Interview clears the appointment.
6. Admin (admin@demo.test) — inspect Users, reopen a role, check Reports and export CSV. Reports cover all applications visible to the current account. They show current stages, not historical transitions.

Create account supports new candidates and recruiters. New recruiters start with no jobs. Candidates can apply once per opening. Closing preserves applications. Each application stores a separate PDF of up to 2 MiB.

## Code map
- app.py creates the database, manages signed sessions, validates submissions and enforces role and ownership checks.
- static/index.html and style.css define the responsive layout. static/app.js renders views, posts forms and generates CSV.
- users has one row per unique email. jobs.owner references a recruiter. applications joins a candidate to a job with a unique pair, PDF bytes, cover note, stage, interview details and submission date.
- GET /api/data loads the signed-in account's dashboard. GET /api/resume/<id> downloads an attachment for the applicant or owning recruiter.
- POST routes under /api include login, register, logout, jobs, jobs/<id>, toggle/<id>, apply/<id> and status/<id>. Send form fields with X-Hire set to 1.
- Run python test_portal.py from the activated environment to check role boundaries, job editing, file validation, applications, interviews and decisions against a temporary database.

## Local classroom use
Use fictional data only. Demo logins are public to anyone with this project. PDF checks cover file markers and size, not malware scanning. Only open trusted files. Do not deploy this local server publicly. The SQLite file hire.db contains private records and uploaded PDFs. Keep it out of shared ZIPs. To reset, stop the server, move hire.db to a private backup folder and restart. Restarting signs users out but retains records when the database remains in place.
