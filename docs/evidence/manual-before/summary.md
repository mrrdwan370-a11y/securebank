# Manual security tests

## Broken access control (IDOR) on transaction detail

**Result:** VULNERABLE

Signed in as omar, opened 1 transactions belonging to other customers, for example id=5 (Sara Adel).

## Transfer from another customer's account (missing server-side ownership check)

**Result:** VULNERABLE

Posting sara's account id as omar moved 1.00 EGP out of sara's account.

## Business logic: negative transfer amount

**Result:** VULNERABLE

A transfer of -500.00 credited omar 500.00 EGP instead of being rejected.

## Business logic: transfer to an account number that does not exist

**Result:** VULNERABLE

25.00 EGP left omar's account with no destination account, so the money disappears.

## Cross-site request forgery on the transfer form

**Result:** VULNERABLE

A transfer posted without any CSRF token was executed (balance 11750.5 -> 11747.5, status 200).

## Brute force against the login form (no rate limit or lockout)

**Result:** VULNERABLE

All 20 wrong-password attempts were processed in 7.8s with no lockout, throttling or CAPTCHA (status codes [200]).

## SQL injection in the login form (boolean oracle and user enumeration)

**Result:** VULNERABLE

The injected username changes the SQL result: 'No account found with that username.' becomes 'Incorrect password for that account.', which is a boolean oracle an attacker can use to enumerate accounts and inject further queries.

## Password change without re-authentication

**Result:** VULNERABLE

A signed-in session could set a new password without knowing the old one, so a stolen session cookie is enough to take the account over.

## Sign-out does not invalidate the session on the server

**Result:** VULNERABLE

After signing out, the old session cookie still opened /dashboard/, so a stolen cookie stays valid.

## Session cookie flags

**Result:** VULNERABLE

HttpOnly=False, Secure=False, SameSite present=True on the session cookie. Raw headers are in 10-session-cookie.txt.

## Verbose debug error page

**Result:** VULNERABLE

An invalid search returned status 500 and a full Django debug page with source code, SQL and settings.

