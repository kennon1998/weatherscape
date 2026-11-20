# Security

Please report security problems privately through GitHub's
[private vulnerability reporting](https://github.com/kennon1998/weatherscape/security/advisories/new)
rather than in a public issue. I aim to reply within a week.

What the API protects:

- No accounts or passwords. Each install sends a random device id; runs and endings are only
  readable by that id, and `DELETE /api/v1/devices/me` removes all of them.
- Coordinates are rounded to about 1 km on the phone before they are sent, and only the rounded
  values are stored.
- Requests are rate limited per device (60 a minute) and bodies over 16 KB are refused.
- Secrets live in GitHub Actions secrets and the host's environment, never in this repository.
