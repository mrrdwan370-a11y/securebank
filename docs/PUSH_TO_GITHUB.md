# Publishing the project to GitHub

The repository is already a git repository with the two tags the documentation
refers to:

* `v1-vulnerable` - the first build, exactly as it was attacked
* `v2-hardened` - the build after every fix, and the one that goes live

Nothing has been pushed anywhere yet, so the GitHub link is still a placeholder in
the documentation.

## Two commands, once the empty repository exists

1. Create an **empty** repository on GitHub called `securebank` (no README, no
   .gitignore - the project already has one).
2. In the project folder, run:

```bash
cd securebank
git remote add origin https://github.com/<your-username>/securebank.git
git push -u origin main --tags
```

`--tags` matters: the two tags are what makes the hardening commit easy to show in
the video and in the presentation.

3. Paste the repository URL into the two placeholders in the documentation
   (section 9.1 and the cover page) and rebuild, or simply replace the text in the
   .docx.

## If the branch is called master

```bash
git branch -M main
git push -u origin main --tags
```

## What goes into the repository

Everything except what `.gitignore` excludes:

* `db.sqlite3` - not committed; `python3 manage.py seed_demo` rebuilds it
* `instance/` - the local secret key file, never committed
* `staticfiles/` - collected static files, rebuilt by `collectstatic`
* `__pycache__/`

`docs/evidence/` **is** committed on purpose: the ZAP reports, the sqlmap logs and
the manual test records are part of what the brief asks us to submit.
