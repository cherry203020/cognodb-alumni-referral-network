"""
main.py

This is the entry point of the web app. Every URL a visitor can go to
("route") is defined here. Each route function:
  1. Gets data by calling a function from queries.py
  2. Passes that data into an HTML template to display it

We deliberately keep this file "thin" - it doesn't write any Cypher
itself, it just calls queries.py and hands the result to a template.
"""

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import verify_connection, close_driver
from app import queries

app = FastAPI(title="Campus Connect - Alumni Referral Network")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# This holds whether we're connected to the database, checked once at startup.
# We use this to show a friendly error page instead of crashing if
# CognoDB is unreachable (a requirement of the assignment).
db_status = {"connected": False, "message": "Not checked yet"}


@app.on_event("startup")
def startup_check():
    connected, message = verify_connection()
    db_status["connected"] = connected
    db_status["message"] = message
    print(message)


@app.on_event("shutdown")
def shutdown_event():
    close_driver()


@app.get("/", response_class=HTMLResponse)
def homepage(request: Request):
    """Homepage: shows every person, so you can pick who you are."""
    if not db_status["connected"]:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": db_status["message"]}
        )

    try:
        people = queries.get_all_people()
        companies = queries.get_all_companies()
    except Exception as e:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": str(e)}
        )

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "people": people, "companies": companies},
    )


@app.get("/profile/{name}", response_class=HTMLResponse)
def profile(request: Request, name: str):
    """Shows one person's skills and workplace."""
    try:
        profile_data = queries.get_person_profile(name)
    except Exception as e:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": str(e)}
        )

    if profile_data is None:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": f"No person named '{name}' found."}
        )

    return templates.TemplateResponse(
        "profile.html", {"request": request, "profile": profile_data}
    )


@app.post("/referrals", response_class=HTMLResponse)
def referrals(request: Request, my_name: str = Form(...), target_company: str = Form(...)):
    """
    The main feature: the multi-hop referral finder.
    Takes a form submission (who you are + target company),
    runs the multi-hop query, and shows results.
    """
    try:
        results = queries.find_referral_paths(my_name, target_company)
        people = queries.get_all_people()
        companies = queries.get_all_companies()
    except Exception as e:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": str(e)}
        )

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "people": people,
            "companies": companies,
            "results": results,
            "searched_name": my_name,
            "searched_company": target_company,
        },
    )


@app.get("/connection/{my_name}/{other_name}", response_class=HTMLResponse)
def connection(request: Request, my_name: str, other_name: str):
    """Shows the shortest path connecting two people."""
    try:
        path = queries.find_connection_path(my_name, other_name)
    except Exception as e:
        return templates.TemplateResponse(
            "error.html", {"request": request, "message": str(e)}
        )

    return templates.TemplateResponse(
        "connection.html",
        {"request": request, "path": path, "my_name": my_name, "other_name": other_name},
    )
