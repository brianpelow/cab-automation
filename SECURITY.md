# Security policy

## Reporting a vulnerability

Open a [private security advisory](https://github.com/brianpelow/cab-automation/security/advisories/new) rather than a public issue. Expect a first response within seven days.

## Scope

The gate decides whether a deployment may proceed, so treat its configuration as production access. `SNOW_TOKEN` should belong to an account that can read changes and create drafts, and cannot approve them. `OPENROUTER_API_KEY` is optional. When it is set, prompt text built from the inputs is sent to OpenRouter, a third party.

## Supported versions

Fixes go to the `main` branch. There are no maintained release branches.
