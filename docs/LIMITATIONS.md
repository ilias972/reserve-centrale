# Limitations

- One database and installation serve one organisation. Multi-tenant SaaS is not implemented.
- User profiles are fixed. Department assignments and limits need to be configured for each installing organisation.
- The workflows have not been validated for every organisation or sector.
- No regulatory certification for medicines, medical devices, lot or expiry tracking, recalls, or cold-chain workflows is claimed.
- The development setup is not a secured deployment. The [self-hosted installation](SELF_HOSTING.md) adds HTTPS, separate secrets, backup and restore. Monitoring, retention, copies of the backups and the security of the server remain the responsibility of whoever runs it.
- Each installation uses one time zone for everyone.
- About ten rarer messages still appear in French, mostly in request corrections, receipts and purchases.
- Web Push is disabled by default. Simulated tests do not prove physical delivery to a device.
- Export and load limits are candidate configuration values, not service commitments.
- The project code is under the MIT License. Third-party code and assets remain under their own licences and notices; see [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).
