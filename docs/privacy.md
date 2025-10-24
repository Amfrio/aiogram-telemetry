# Privacy

`aiogram-telemetry` avoids persisting personally identifiable information by default. Labels are sanitized to remove unusual characters and truncated to 80 characters. The `@track` decorator accepts only `feature`, `phase`, and `route` attributes.

Future releases will introduce anonymization hooks in `utils.privacy.scrub_payload`. Until then, ensure your handlers avoid attaching sensitive data to telemetry attributes.
