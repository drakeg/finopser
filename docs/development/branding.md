# White-label appearance

Finopser defaults to its original name, tagline and accent. Go to **Administration → Appearance** (also available to eligible administrators during guided setup).

- A deployment administrator (Django superuser) manages the public presentation defaults.
- Organization owners and delegated organization admins manage overrides for their own workspace; other members can see but not change them.
- Blank fields inherit deployment defaults, or built-in defaults where no deployment configuration exists. Use defaults then Save branding to reset.
- The display name is limited to 80 characters, tagline to 160, and accent to a hex color. Accent is decorative to preserve readable contrast. No remote images, arbitrary CSS or HTML are accepted.
- Anonymous pages never use tenant-specific settings. Attribution remains visible and CSV/report and notification formats are unchanged.

Migration 0033 adds two optional settings tables with no changes to existing records. Back up the database before deployment; normal migration applies the tables automatically. Rolling back the application code preserves the settings tables, while reversing migration 0033 deletes saved branding profiles only. Do not reverse a migration on a shared database without backup and review.

Test with two separate organizations, a viewer, a delegated admin, a deployment superuser and an anonymous session. Confirm persistence, authorization, isolation and inheritance. Live browser acceptance remains outstanding.
