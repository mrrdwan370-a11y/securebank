# Manual security tests

## Broken access control (IDOR) on transaction detail

**Result:** BLOCKED

Signed in as omar, only his own transactions were readable (4 accessible ids).

## Transfer from another customer's account (missing server-side ownership check)

**Result:** BLOCKED

Posting sara's account id as omar did not move money (status 200).

## Business logic: negative transfer amount

**Result:** BLOCKED

A transfer of -500.00 was rejected or ignored (balance 11274.5 -> 11274.5, status 200).

## Business logic: transfer to an account number that does not exist

**Result:** BLOCKED

The transfer was refused, balance unchanged (11274.5 -> 11274.5, status 200).

## Cross-site request forgery on the transfer form

**Result:** BLOCKED

A transfer posted without a CSRF token was rejected (status 403).

## Brute force against the login form (no rate limit or lockout)

**Result:** BLOCKED

After repeated failures the application refused further attempts ([200]).

## SQL injection in the login form (boolean oracle and user enumeration)

**Result:** BLOCKED

A normal unknown user and an injected username return the same message: 'Invalid username or password.'.

## Password change without re-authentication

**Result:** BLOCKED

The change was refused without the current password (status 200).

## Sign-out does not invalidate the session on the server

**Result:** BLOCKED

Replaying the cookie after sign-out was refused (status 302).

## Session cookie flags

**Result:** BLOCKED

HttpOnly=True, Secure=False, SameSite present=True on the session cookie. The Secure flag is only set when the application is served over HTTPS (SECUREBANK_HTTPS=1), which is the deployment configuration; this test runs over plain HTTP on 127.0.0.1 so the flag is omitted to keep the local session usable. Raw headers are in 10-session-cookie.txt, the HTTPS-mode proof is in 12-https-cookie.txt.

## Verbose debug error page

**Result:** BLOCKED

An invalid search returned status 200 and no debug information.

