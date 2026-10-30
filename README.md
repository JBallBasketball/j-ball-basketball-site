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

| To change… | Edit |
| --- | --- |
| About text, tagline, contact info, signup/tournament cards | `app/content.yaml` |
| Photos (logo, hero, tournament cards) | Replace files in `app/static/img/` (keep the same name, or update the path in `content.yaml`) |
| Sponsors / event photos | Upload to the Google Drive folders, then press the buttons on `/admin/` |
| Standings | The standings Google Sheet |
| Calendar events | The J-Ball Google Calendar |
| Navbar links | `app/templates/partials/navbar.html` |
| Footer | `app/templates/partials/footer.html` |
| Page layout / markup | `app/templates/<page>.html` (they all extend `base.html`) |
| Styles | `app/static/css/style.css` (on top of Bootstrap 5) |

## Project layout

```
app/
  __init__.py          app factory; makes content.yaml available to every template as `content`
  content.yaml         editable site text
  views.py             page routes + admin login
  api.py               JSON endpoints used by the page scripts + contact form
  database.py          MongoDB / Google Sheets / Google Drive access
  mail.py              sends contact form emails through Gmail
  templates/
    base.html          shared <head>, navbar, footer, scripts
    partials/          navbar, footer, contact section, icons, analytics
    *.html             one template per page
  static/
    css/style.css
    js/                one small script per page feature
    img/
    robots.txt, sitemap.xml
main.py                local entry point
index.py               Vercel entry point
```

## Contact form setup

The contact form emails messages to `MAIL_RECIPIENT` through Gmail SMTP. To set it up:

1. Turn on 2-Step Verification for the sending Gmail account.
2. Create an App Password at https://myaccount.google.com/apppasswords.
3. Set `MAIL_USERNAME`, `MAIL_APP_PASSWORD`, and optionally `MAIL_RECIPIENT` in Vercel's environment variables (and in `.env` for local testing).
