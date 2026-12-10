# Recorded demonstration - shooting script

This is the script for the practical video that is uploaded to Drive and linked in
the documentation. It is written for one presenter sitting in front of the laptop,
screen recording only, about 10-12 minutes.

**Before recording**

1. Two terminals ready: one for the vulnerable build, one for the secured build.
2. `git checkout v1-vulnerable` in the project folder, `python3 manage.py runserver 127.0.0.1:8001`.
3. A browser window with the customer account `omar / Passw0rd!` and a second
   window (or private window) for `admin / Admin@12345`.
4. The ZAP reports (`docs/evidence/zap-before/`, `zap-after/`) and the sqlmap logs
   open in tabs, so you can cut to them.
5. Turn on Do Not Disturb. Do not show any password that belongs to a real account.

**Take 1 - who we are and what we built (2 min)**

* Slide 1 and 2 of the deck: the organization, the portal, the team.
* Browser: home page, registration (register a throwaway customer), sign-in as omar.
* Show the dashboard, make a normal transfer, open the receipt, search the history.
* Sign in as `admin`: the console, the customers page, the transfers page, the
  security page. Say out loud: "the customer role cannot see any of this".
* Terminal: `sqlite3 db.sqlite3 ".tables"` and `.schema banking_bankaccount` to show
  the five tables and the Decimal balance column.

**Take 2 - the attacks on the first build (4 min)**

Narrate each attack with the balance before and after on screen.

1. **IDOR**: as omar, open `/transactions/5/` - a transfer between Sara and Karim.
   Point at the account holder name. That receipt is not his.
2. **Transfer from another customer's account**: open the transfer form, use the
   browser developer tools to change the `from_account` value to Sara's account id,
   submit, then reload the admin accounts page to show Sara's balance dropped.
3. **Negative amount**: transfer `-500` to Sara. Show omar's balance go up.
4. **Ghost destination**: transfer 25 to account `9999999999`. Show the money leave
   and nothing arrive.
5. **CSRF**: show the transfer view has no CSRF check - post the form from a local
   HTML file with no token, and the transfer still goes through.
6. **Brute force**: run the loop of twenty wrong passwords in the terminal; nothing
   stops it.
7. **sqlmap**: run the command from section 6.3 and let it dump the users and the
   balances. Cut to the CSV.
8. **ZAP**: open the before report, point at the High SQL injection, the missing CSP
   and the cookie alert. Give the totals: 2 High, 20 Medium, 38 Low.

**Take 3 - the fixes (2 min)**

* Terminal: `git show v2-hardened -- banking/views.py accounts/views.py` and walk
  through the login query, the transfer transaction and the receipt ownership check.
* Show `settings.py` for the cookie flags, the validators and the secret key handling,
  and `middleware.py` for the CSP.

**Take 4 - the same attacks against the secured build (3 min)**

Restart with the hardened build, then repeat, in the same order:

1. Same receipt URL - now 404.
2. Same forged `from_account` - refused, balance unchanged.
3. Negative amount - refused with a message.
4. Ghost destination - refused, no money moves.
5. CSRF post with no token - 403.
6. Brute force - after five attempts, the lockout message.
7. sqlmap - "all tested parameters do not appear to be injectable".
8. ZAP after report - no High, Medium or Low findings.

**Take 5 - the live portal (1 min)**

* Open the deployed HTTPS URL, sign in, show the padlock, and in developer tools show
  the `sessionid` cookie is HttpOnly, Secure and SameSite=Lax.
* Run `SECUREBANK_HTTPS=1 python3 manage.py check --deploy` and show "no issues".

**Take 6 - close (30 s)**

* Back to the deck: the five lessons and the next steps (MFA, e-mail reset tokens,
  WAF and central logging).

**After recording**

1. Upload to Drive, set the link to "anyone with the link can view".
2. Paste it into the documentation where the placeholder is (section 9.3) and into the
   deck's deployment slide if you want it there.
3. Keep the video under the size limit your Drive plan allows; 1080p at 30 fps is fine.
