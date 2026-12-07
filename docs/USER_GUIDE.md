# User guide

This guide provides screenshots for the different application roles. The
quick-start and role overview are also included in the
[README](../README.md#user-guide).

## Prepare demo users

After installing the app, apply migrations and create the demo country data:

```bash
python manage.py migrate
python manage.py seed_data
```

Then create login-capable users:

```bash
python manage.py seed_users
```

`seed_users` prompts for a separate password for each new account. It does not
set default passwords, and the passwords are not stored in this guide. The
seeded usernames and country assignments are:

| Username                 | Role                  | Country assignment   |
| ------------------------ | --------------------- | -------------------- |
| `demo-lep-admin`       | LEP Administrator     | All active countries |
| `demo-country-admin`   | Country Administrator | Westeros             |
| `demo-country-officer` | Country Officer       | Essos                |

Open `http://127.0.0.1:8000/accounts/login/` and sign in with a seeded username
and the password entered during `seed_users`.

## Sign-in page

Enter the username and password for one of the accounts above.

![VE Operations sign-in page](screenshots/login.png)

## LEP Administrator

The LEP Administrator can view the central dashboard and all active country
dashboards. On login, the central dashboard is loaded. This role does not
require a country membership.

![Central dashboard for the LEP Administrator](screenshots/lep-administrator.png)

## Country Administrator

The demo Country Administrator is assigned to Westeros and is sent to that
country's operational dashboard on login. The page shows country totals,
status counts, and paginated recent records.

![Westeros dashboard for the Country Administrator](screenshots/country-administrator.png)

## Country Officer

The demo Country Officer is assigned to Essos. The officer sees the operational overview and records for that assigned country.

![Essos dashboard for the Country Officer](screenshots/country-officer.png)
