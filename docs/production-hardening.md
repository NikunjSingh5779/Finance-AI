# Production security posture

This document records the security controls that can be verified from the repository and connected production services. It does not change production service settings.

## Render forwarded client IP handling

The Render web service is publicly reachable at `https://finance-ai-u9bo.onrender.com`. The immediate peer connecting to Uvicorn is Render's ingress, not Cloudflare's edge. Do not configure Uvicorn with Cloudflare's published IP ranges: those ranges do not identify the peer that connects to the Render container.

Render's public documentation describes service outbound IP ranges and inbound IP access rules, but does not publish a stable inbound reverse-proxy peer CIDR list that can safely be used for Uvicorn's `--forwarded-allow-ips` setting. Therefore the Dockerfile retains `--forwarded-allow-ips='*'` for now, with the residual risk documented beside the command.

**Residual risk:** because the Render service accepts public traffic, a direct caller can send a forged `X-Forwarded-For` header. Uvicorn may trust it and the application's per-IP limiter can be evaded. Revisit this if Render publishes an authenticated/stable inbound proxy allowlist or the origin is restricted to an authenticated Cloudflare-to-Render path.

## Cloudflare edge rate limiting

The current Pages project is served on `finance-ai-61h.pages.dev` and has no custom domain attached. A zone-level WAF rule applies when requests pass through a custom domain in a Cloudflare zone; it does not protect direct requests to the public Render service URL. Cloudflare documents that a proxied custom-domain CNAME sends requests through the zone and applies zone WAF settings.

To add an edge control, attach a custom domain to the Pages project and ensure its DNS record is proxied through the Cloudflare zone. Then create the following zone-level rule in **Security rules → Create rule → Rate limiting rules**:

| Setting | Value |
|---|---|
| Rule name | FinanceAI auth brute-force guard |
| Expression | `http.request.uri.path in {"/auth/login" "/auth/signup" "/auth/password/recovery"}` |
| Counting characteristic | IP |
| When rate exceeds | 10 requests in 10 seconds |
| Action | Block |
| Mitigation timeout | 10 seconds |

This is a conservative starter threshold, not a guarantee of exact origin request counts; Cloudflare documents that counter updates can lag by a few seconds. The Free plan supports one rate-limiting rule, IP counting, and 10-second counting/mitigation periods. Review Security Events after enabling it and tune only if legitimate users are blocked.

**Important origin caveat:** the public Render URL remains reachable independently of the Pages custom domain. The Cloudflare rule protects traffic that passes through the zone, not requests made directly to Render. Do not treat it as a replacement for application-level limits or origin access controls.

## Supabase Auth protection

In the Supabase dashboard, open the production project **finance-ai-sg → Authentication → Rate Limits**. Verify that sign-up/sign-in, verification, and token endpoint limits are enabled and set to appropriate values. Supabase documents default IP-based limits of 30 sign-up/sign-in requests per 5 minutes and 150 token endpoint requests per 5 minutes; these values are configurable. The current project connection does not expose its live Auth rate-limit configuration, so those settings have not been independently confirmed.

The Supabase Security Advisor also reports **Leaked Password Protection Disabled** for this project. This is separate from endpoint rate limiting. Supabase documents leaked-password protection as a Pro-plan-and-above feature; enable it in the project's Auth password-security settings if the subscription supports it.

## References

- [Cloudflare rate-limiting rules and plan availability](https://developers.cloudflare.com/waf/rate-limiting-rules/)
- [Create a zone rate-limiting rule in the dashboard](https://developers.cloudflare.com/waf/rate-limiting-rules/create-zone-dashboard/)
- [Cloudflare Pages custom domains and zone WAF behavior](https://developers.cloudflare.com/pages/configuration/custom-domains/)
- [Render outbound IP addresses](https://render.com/docs/outbound-ip-addresses)
- [Render inbound IP rules](https://render.com/docs/inbound-ip-rules)
- [Supabase Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits)
- [Supabase password security](https://supabase.com/docs/guides/auth/password-security)
