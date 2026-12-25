# Planner App: Privacy and Security Checklist

A staged plan for securing the planner app before any real client data goes in. Tick items as you complete them. This is a practical checklist, not legal advice: where an item depends on a tester’s professional obligations, get advice from a qualified adviser.

## How to use this checklist

- Items marked with a box are tasks: `- [ ]` becomes ticked when done.
- For every settings or template change: test locally, commit, push, then on PythonAnywhere run `git pull` and click **Reload**. Only items that add a package or a migration need more (those say so).
- Work through each part in order. Part 1 is quick wins. Part 2 is larger jobs. Part 3 lists what must be true before each stage of testing.

## Where things stand

- **Stage A (current):** only the owner uses the app, with fictional data. The rule to keep: no real client data until the gates in Part 3 are met.
- Already in place: login required, per-user filtering of all data, 404 for other users’ records, CSRF protection, HTTPS, secure cookies, debug off, secret key kept out of the repo.

---

## Part 1: Quick wins (roughly an hour or less each)

### 1.1 Protect the accounts that control the app

Anyone who gets into these can read or replace everything, bypassing the app’s own login.

- [x] Turn on two-factor authentication for your GitHub account.
- [x] Turn on two-factor authentication for your PythonAnywhere account if its Account page offers it.
- [x] Use long, unique passwords (a password manager helps) for GitHub, PythonAnywhere and the email address tied to both.

### 1.2 Clean up the app’s own accounts

Your local database, including password hashes, was once committed to the repository. Changing passwords makes those hashes useless.

- [x] On the live site, open `/admin/`, then Users, and delete test accounts such as `test_user_2`.
- [x] Change the password of every remaining account: `python manage.py changepassword USERNAME` in a PythonAnywhere console with the virtualenv active.
- [x] Create a separate everyday account with **staff and superuser unticked**, and keep the superuser account for administration only.
- [x] Confirm no tester account has staff or superuser status.

### 1.3 Require longer passwords

In `config/settings.py`, find `AUTH_PASSWORD_VALIDATORS` and give the minimum-length validator an option:

```python
{
    'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    'OPTIONS': {'min_length': 12},
},
```

- [x] Add the option and confirm a short password is rejected on the change-password page.

### 1.4 Tighten the production settings

Inside the existing `if PRODUCTION:` block in `settings.py`, keep the two secure-cookie lines you already have and add:

```python
    SECURE_HSTS_SECONDS = 3600
    SESSION_COOKIE_AGE = 60 * 60 * 24
```

- `SECURE_HSTS_SECONDS` tells browsers to use HTTPS only for this site. Start at one hour. After a few weeks without problems, raise it to `31536000` (one year). Do not add the subdomain or preload options.
- `SESSION_COOKIE_AGE` of 24 hours means a stolen or forgotten session expires within a day. Change the number if daily re-login is too annoying on your phone.

Also, on the PythonAnywhere **Web** tab, switch on **Force HTTPS**. Use that toggle instead of Django’s `SECURE_SSL_REDIRECT`, which can cause a redirect loop behind PythonAnywhere’s proxy unless extra proxy settings are added.

- [x] Add the two settings and deploy.
- [x] Turn on Force HTTPS on the Web tab and confirm the site still loads.
- [ ] Diary a date to raise the HSTS value to one year.

### 1.5 Run Django’s deployment check

In a PythonAnywhere Bash console (virtualenv active, project folder), load the production variables for this one session, then run the check:

```bash
export DJANGO_SECRET_KEY='paste-the-live-key-here'
export DJANGO_ALLOWED_HOSTS='USERNAME.pythonanywhere.com'
python manage.py check --deploy
```

- [ ] Run it and read every warning. Fix the ones you can, and note why you are accepting any that remain (for example the SSL redirect warning, if you use the Force HTTPS toggle).

### 1.6 Move the admin address

In `config/urls.py`, change `path('admin/', ...)` to something less obvious, for example `path('manage-planner/', admin.site.urls)`. Links built with `{% url 'admin:index' %}` follow automatically.

- [ ] Change the path, deploy, and confirm the nav’s Admin link still works and `/admin/` now returns a 404.

### 1.7 Keep sensitive identifiers out of free-text fields

In `ItemForm.Meta` in `events/forms.py`, add:

```python
help_texts = {
    'title': 'Keep titles free of tax file numbers, bank details and birth dates.',
    'notes': 'Do not enter tax file numbers, bank details, passwords or birth dates.',
}
```

Then show the hint in `events/templates/events/_field.html`, inside the non-checkbox branch, directly after `{{ field }}`:

```html
{% if field.help_text %}<div class="form-text">{{ field.help_text }}</div>{% endif %}
```

- [ ] Add the hint text and confirm it appears under the title and notes fields.
- [ ] Consider letting users give clients a code name instead of a full name.

### 1.8 Add an off switch for the location lookup

Address suggestions send typed addresses to Komoot’s Photon service, and the map sends tile requests to OpenStreetMap. A setting lets you turn both off.

1. In `settings.py`: `LOCATION_LOOKUP_ENABLED = True`
2. In `events/context_processors.py`, add this key to the dictionary returned by `site_info`: `'LOCATION_LOOKUP_ENABLED': settings.LOCATION_LOOKUP_ENABLED`
3. In `item_form.html`, wrap the Leaflet stylesheet link (in `extra_head`) and the Leaflet script tag plus the location script (in `scripts`) in `{% if LOCATION_LOOKUP_ENABLED %}` ... `{% endif %}`.

With the setting `False`, the location field is plain text with no outside calls.

- [ ] Add the switch and test both settings.
- [ ] Set it to `False` before any real addresses are entered, unless you have accepted the third-party flow.

### 1.9 Make backups you control

In a PythonAnywhere Bash console:

```bash
mkdir -p ~/backups && chmod 700 ~/backups
sqlite3 ~/calendar-daz/db.sqlite3 ".backup '$HOME/backups/db-$(date +%F).sqlite3'"
find ~/backups -name 'db-*.sqlite3' -mtime +30 -delete
```

The `.backup` command is safe to run while the site is live. Free accounts have no scheduled tasks, so this is a manual routine: pick a day each week.

- [ ] Run the backup once and confirm the file appears.
- [ ] Download a copy from the **Files** tab to a drive with disk encryption turned on.
- [ ] Practise a restore on your computer: copy the backup over a spare `db.sqlite3` and run the app.
- [ ] Put the weekly backup in your calendar.

### 1.10 Check the repository

- [ ] Decide whether the GitHub repo should be private. A private repo means PythonAnywhere needs a credential to pull (a fine-grained read-only access token over HTTPS). If you keep it public, make sure it holds only test data.
- [ ] Confirm the live secret key was never committed. Run, using the first 12 characters of the live key: `git log --all --oneline -S'FIRST-12-CHARS'`. It should print nothing. If it prints a commit, generate a new key and update the WSGI file.

### 1.11 Test isolation on the live site

- [ ] Create a temporary second user in the admin, add a client and an item as that user, and confirm you cannot see them from your account and vice versa.
- [ ] While logged in as the temporary user, paste the address of one of your items (`/<id>/edit/`) and confirm you get the styled 404 page.
- [ ] Delete the temporary user.

### 1.12 Publish a plain-language privacy notice (draft)

Add a public page (no login needed) so testers can read it before signing in.

- `events/views.py`: `def privacy(request): return render(request, 'events/privacy.html')`
- `events/urls.py`: `path('privacy/', views.privacy, name='privacy'),`
- A template that extends `events/base.html` and holds the text below.
- A footer link in `base.html`: `<footer class="container py-3 small"><a href="{% url 'privacy' %}">Privacy notice</a></footer>`

The notice should cover, in plain language:

- what the app stores (accounts, clients, items, notes, locations)
- where it is stored (PythonAnywhere, and the region; confirm the current region before stating it)
- who can see it (each user sees their own data; the administrator can see everything)
- which outside services are used (address search and map tiles, and the CDNs, while enabled)
- what not to enter (tax file numbers, bank details, birth dates)
- how long data is kept and how to ask for deletion
- who to contact

* [ ] Write the draft and publish the page.
* [ ] Have it read by someone who is not you, and fix anything unclear.

---

## Part 2: Larger jobs (more time, learning or money)

### 2.1 Two-factor login for the app itself

A password alone is thin protection for client information. Options are `django-allauth` with its MFA support, or `django-otp`. Each replaces or extends the login flow, so treat it as its own mini-project, done in small steps with a local test first.

- [ ] Choose a package and read its current documentation.
- [ ] Build and test locally with two users.
- [ ] Deploy (new package: `pip install -r requirements.txt` and `migrate` on the server).
- [ ] Record recovery codes safely, and write down the lost-device procedure.

### 2.2 Limit repeated login attempts

Django does not throttle password guessing. The `django-axes` package locks out repeated failures. A sketch of the settings (setting names change between versions, so check its current documentation):

```python
# add 'axes' to INSTALLED_APPS
# add 'axes.middleware.AxesMiddleware' as the LAST item in MIDDLEWARE
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # hours
```

Important: behind PythonAnywhere’s proxy, make sure the real visitor address is read correctly. If every request appears to come from the proxy, one lockout could block everyone.

- [ ] Install, configure and test locally, including a deliberate lockout.
- [ ] Test on the live site with a throwaway account.
- [ ] Know how to clear a lockout (`python manage.py axes_reset`).

### 2.3 Delete and export features

- [ ] A “Delete client” page, following the pattern of the category pages, with an “are you sure” step that states how many items go with it.
- [ ] A way for a user to export their own data (CSV or JSON of clients and items).
- [ ] A documented process for deleting an account and its data, and a retention rule for deleted data and old backups.

### 2.4 Stop depending on outside hosts for page assets

Bootstrap, Bootstrap Icons and Leaflet currently load from CDNs, so each visitor’s address reaches those hosts.

- [ ] Download the files into `events/static/events/vendor/`.
- [ ] Point `base.html` and `item_form.html` at `{% static %}` paths.
- [ ] Run `collectstatic` and test with the network tab open to confirm no outside requests remain (apart from address search and map tiles, if enabled).

### 2.5 Decide on hosting

The free tier offers no Australian region (only US and EU systems were found), disclaims any guarantee of security, expires apps without an occasional extend click, and eventually deletes inactive accounts.

- [ ] Confirm PythonAnywhere’s current regions, terms and paid-plan features.
- [ ] If a tester is a registered tax or BAS agent, read the Tax Practitioners Board guidance on cloud computing and offshoring before using any hosted tool for client information.
- [ ] Compare alternatives, including Australian-hosted options, on price, backups, access controls and region.
- [ ] Decide, and record the reasons.

### 2.6 A routine for keeping software patched

- [ ] Subscribe to Django’s security announcements.
- [ ] Monthly: run `pip list --outdated` locally, update Django within its supported release line, run the app, then deploy.
- [ ] Pin versions in `requirements.txt` and commit the changes.

### 2.7 Write an incident plan

One page, kept somewhere you can reach without the app:

- [ ] How you would notice a problem (strange logins, missing data, a tester’s report).
- [ ] First steps: change all passwords, generate a new secret key (this logs everyone out), review the error log, restore a clean backup.
- [ ] Who must be told, and when. Regulated users may have notification duties to clients, the regulator or the OAIC; check these with their adviser.

### 2.8 An audit trail (optional)

Packages such as `django-simple-history` record who changed what and when. Useful if a regulated user needs to explain changes later.

- [ ] Decide whether it is needed. If so, add it to the `Item` and `Client` models and test the migration locally.

### 2.9 Written terms for testers and professional advice

- [ ] A short agreement stating what the app is, its limits (including no guarantee of availability), who is responsible for what, and what data may be entered.
- [ ] Ask the tester’s own professional adviser, or a privacy lawyer, whether using the app for real client information is appropriate for their obligations.
- [ ] Recheck whether the Privacy Act’s small-business exemption has changed, since reform is in progress.

### 2.10 Encryption of stored data (optional, low priority)

SQLite files are not encrypted by default. Options such as database-level encryption or encrypting sensitive fields are heavy for a small app. Revisit only if a tester’s obligations require it.

---

## Part 3: Gates between stages

### Before Stage B (minimised real data: client codes only, no addresses, no identifiers)

- [ ] All of Part 1 complete.
- [ ] The tester’s professional role and obligations confirmed.
- [ ] Privacy notice published and read by the tester.
- [ ] Location lookup switched off.
- [ ] Backups running and a restore practised.

### Before Stage C (real client data)

- [ ] Two-factor login (2.1) and login throttling (2.2) live.
- [ ] Hosting decision made and recorded (2.5).
- [ ] Delete and export working (2.3).
- [ ] Incident plan written (2.7).
- [ ] Written terms agreed (2.9), and professional advice taken where the tester is regulated.

## Review dates

- [ ] Review this checklist every three months, and whenever the Privacy Act or the tester’s obligations change.
