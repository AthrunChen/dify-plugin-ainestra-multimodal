# Privacy Policy — Ainestra Cloud Multimodal Dify Plugin

## Data Transmitted to External Services

When a Dify workflow or agent invokes a tool in this plugin, only the explicit tool parameters (such as prompt text, model identifier, aspect ratio, duration, resolution, optional HTTPS reference image URL, or task identifier) are transmitted over HTTPS to `https://api.ainestracloud.com` (or a user-configured HTTPS-compatible base URL), authenticated with the user's Ainestra Cloud API key.

When saving credentials, the plugin calls `GET /v1/models` solely to verify the API key without generating media or consuming generation quota.

## Data Storage & Retention

This plugin does not store, persist, or log prompts, generated media URLs, or API keys outside Dify's native secret credential store and workflow outputs. No third-party analytics or telemetry SDKs are included.

## Security & Support

- **Platform Website**: https://ainestracloud.com/
- **API Documentation**: https://docs.ainestracloud.com/
- **Source Repository**: https://github.com/AthrunChen/dify-plugin-ainestra-multimodal
- **Contact**: support@ainestracloud.com
