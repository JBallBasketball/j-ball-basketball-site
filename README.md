# J-Ball Basketball Website

Source for [jballbasketball.com](https://www.jballbasketball.com/): a Flask app with Jinja templates and Bootstrap 5, deployed on Vercel.

## Running locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # fill in the values you need
.venv/bin/python main.py    # http://127.0.0.1:5000
```

All the pages render without credentials. Without them, sponsors, photos, standings, and the contact form won't load data or send mail, since those need MongoDB, Google, and Gmail. The calendar only loads events on the real domain, because the Google Calendar API key is restricted to it.

## Where to edit things

Most of the site is edited on the admin page (`/admin/`), which has a tab per page plus Settings and History:

| To change… | Edit |
| --- | --- |
| Page text, tournaments, merch items, contact info, photos on those pages | `/admin/` tabs (Home, Photos, Signup, Merch, Contact) |
| Calendar, standings sheet, Drive folders, where form emails go | `/admin/` Settings tab |
| Undo a change | `/admin/` History tab |
| Sponsors / event photos | Upload to the Google Drive folders, then press the buttons on the `/admin/` Dashboard |
| Standings | The standings Google Sheet |
| Calendar events | The J-Ball Google Calendar |
| Defaults for the admin-editable content | `app/content.yaml` (used until a section is saved in the admin page, or after "Reset to defaults") |
| Which fields the admin page offers | `app/content_schema.py` (plus a default in `content.yaml`) |
| Navbar links | `app/templates/partials/navbar.html` |
| Footer | `app/templates/partials/footer.html` |
| Page layout / markup | `app/templates/<page>.html` (they all extend `base.html`) |
| Styles | `public/static/css/style.css` (on top of Bootstrap 5) |

### How admin-edited content works

Saved sections are stored in MongoDB (`site_content`), and every save, restore, and reset is logged in
`site_content_history` (the newest 200 are kept). Sections nobody has saved follow `content.yaml`. Staging and
production share the database, so they also share this content: edits on stage show up on the live site.

Each server instance reuses the content it read for 10 seconds, so a save can take that long to show up
everywhere. If MongoDB is unreachable, public pages fall back to the last content they saw (or the defaults),
and the admin page turns editing off rather than risk saving over newer content.

To make something new editable: add a `Field` to the right section in `content_schema.py`, give it a default in
`content.yaml`, and use it in a template as `content.<section>.<key>` (Markdown fields with `| markdown`, images
with `image_url(...)`).

Uploaded images go to Vercel Blob (see below). Replaced images aren't deleted, since the history may still use them.

## Project layout

```
app/
  __init__.py          app factory; makes the site content available to every template as `content`
  content.yaml         defaults for the admin-editable content
  content_schema.py    what the admin page can edit: sections, fields, validation
  content.py           loads content (content.yaml + saved changes in MongoDB), saves it, keeps history
  admin.py             admin page and its API (/api/admin/...)
  formatting.py        Markdown rendering (sanitized) and image URLs for templates
  uploads.py           admin image uploads to Vercel Blob
  views.py             page routes
  auth.py              admin login through Google sign-in
  api.py               JSON endpoints used by the page scripts + contact form
  database.py          MongoDB / Google Sheets / Google Drive access
  mail.py              sends contact and merch form emails through Gmail
  turnstile.py         checks the contact form's Cloudflare Turnstile spam token
  templates/
    base.html          shared <head>, navbar, footer, scripts
    partials/          navbar, footer, contact section, icons, analytics, admin form fields
    *.html             one template per page
public/                served by Vercel's CDN without running Flask (Flask serves it in local development)
  static/
    css/style.css
    js/                one small script per page feature (admin-editor.js runs the admin content editor)
    img/
  robots.txt, sitemap.xml
main.py                entry point: Vercel finds the `app` here, and `python main.py` runs it locally
.python-version        Python version Vercel uses
```

## Deployment

Vercel detects the Flask app on its own (no `vercel.json` needed): it runs `app` from `main.py` as one function and
installs `requirements.txt`. Everything in `public/` is served from Vercel's CDN before a request reaches Flask,
which is why the static files live in `public/static/` instead of Flask's usual `app/static/`.

## Contact form setup

The contact form and the merch order form email submissions through Gmail SMTP to the address on the admin page's Settings tab (which defaults to `MAIL_RECIPIENT`). Each form tags the address, so contact messages go to `jballbasketball+contact@gmail.com` and merch orders to `jballbasketball+merch@gmail.com`. Gmail delivers both to the normal inbox, but you can make a Gmail filter on `to:jballbasketball+merch@gmail.com` (or `+contact`) to label them. Use the plain address, without a `+`. To set it up:

1. Turn on 2-Step Verification for the sending Gmail account.
2. Create an App Password at https://myaccount.google.com/apppasswords.
3. Set `MAIL_USERNAME`, `MAIL_APP_PASSWORD`, and optionally `MAIL_RECIPIENT` in Vercel's environment variables (and in `.env` for local testing).

Spam is blocked two ways: a hidden "website" field that only bots fill in, and [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/), which checks each visitor (usually without them noticing) before the message is sent. To set up Turnstile:

1. In the [Cloudflare dashboard](https://dash.cloudflare.com/?to=/:account/turnstile), add a Turnstile widget with the hostnames `jballbasketball.com` and `www.jballbasketball.com`, in Managed mode.
2. Set its site key and secret key as `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY` in Vercel's environment variables.
3. For local testing, use Cloudflare's test keys from `.env.example` instead, since the real keys only work on the real domain.

If the Turnstile keys are missing, the contact and merch forms reject every message, so set them before deploying.

## Admin login setup

Admins sign in at `/admin-login/` with their Google account. Only the accounts listed in `ADMIN_EMAILS` get in, and a login lasts 8 hours. To set it up:

1. In the [Google Cloud console](https://console.cloud.google.com/auth/clients), in the same project as the service account, set up the OAuth consent screen (External, with just your app name and a support email), then create an OAuth client of type **Web application**.
2. Add these **Authorized redirect URIs**:
   - `https://jballbasketball.com/admin-login/callback/`
   - `https://www.jballbasketball.com/admin-login/callback/`
   - `http://127.0.0.1:5000/admin-login/callback/` (for local testing)
3. Set `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and `ADMIN_EMAILS` (comma separated) in Vercel's environment variables and in `.env`.
4. Make sure `SECRET_KEY` is long and random (`python3 -c "import secrets; print(secrets.token_hex(32))"`), since it signs the login cookie. Changing it logs every admin out.

To remove an admin, take their email out of `ADMIN_EMAILS` and redeploy. Their login stops working right away.

## Image uploads (Vercel Blob)

Images uploaded on the admin page are stored in a public Vercel Blob store connected to the Vercel project,
which gives the deployments their credentials. The admin page shrinks photos to at most 2400px before uploading,
since Vercel rejects requests over 4.5 MB.

To test uploads locally, copy the store's read-write token into `.env` as `BLOB_READ_WRITE_TOKEN`. Local uploads go
to the same store as the live site.
