# Final Project Plan: GarageLog

## What it is
For my final project I'm making **GarageLog**, a website for keeping track of car maintenance. I don't think most people really keep track of when they last got an oil change or rotated their tires. I know I usually just go off the sticker on the windshield. So the idea is you add your car, log any service you get done, and the site tells you what's coming up or what's overdue based on your mileage.

Another thing I want to add: you type in your VIN and it fills in the make, model, and year for you, using a free API from the NHTSA (the government vehicle database).

## Who it's for
- Regular drivers who want an easy way to keep their service history in one place
- People selling a used car, because having all the maintenance records makes the car look a lot better to buyers
- Newer drivers who don't really know what maintenance their car needs or how often

## Main features
1. **Add a car.** Enter the VIN and it auto-fills the car info. You can also just type it in yourself.
2. **Log a service.** A form for the date, mileage, what got done, cost, and notes. JavaScript checks it before it submits, so the VIN has to be 17 characters and the mileage can't be lower than last time.
3. **Car details page.** Each car gets its own page (`/car/<id>`) showing its full service history, pulled from the database by Flask.
4. **Maintenance reminders.** Flask figures out what's due next (like an oil change every 5,000 miles), and anything overdue shows up in red.
5. **Filter and sort.** You can filter the history by service type and see your total spent, without the page reloading.

## Pages
- **Home / My Garage** (`/`): all your cars and what's due soon
- **Add Car** (`/add-car`): the form to add a new car
- **Car Details** (`/car/<id>`): history and reminders for one car
- **Log Service** (`/car/<id>/log`): the form to add a service
- **Maintenance Guide** (`/schedule`): a basic chart of how often to do common stuff
- **About** (`/about`): what the site is and how to use it

Every page will use the same nav bar through a `base.html` template.

## How it all connects
```
Browser (HTML/CSS)  --forms/links-->  Flask (app.py)  <-->  SQLite database
       |                                   |
  JavaScript --fetch--> NHTSA VIN API      |
       <-------- Jinja2 pages sent back ---
```

## What I'm using
- **HTML/CSS:** page layout. I'm going to try to make it look decent on a phone too.
- **JavaScript:** form validation, the VIN auto-fill, and the filtering and totals on the history page
- **Flask + Jinja2:** routes, templates, and handling the forms
- **SQLite:** saving the cars and the service records
- **Git/GitHub:** I'll make a branch for each feature, merge it into main when it works, and commit regularly so the progress shows

## Plan for the next few weeks
- **Week 12:** Set up the repo, the base template and nav bar, the simple pages, and the database
- **Week 13:** Get the forms working, the car details page, the JS validation, and the VIN lookup, so I have a working prototype for the check-in
- **Week 14:** Add the reminders and filtering, clean up the styling, then write the report and record the demo
