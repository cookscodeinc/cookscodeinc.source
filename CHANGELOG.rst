=================================
cookscodeinc source Release Notes
=================================

.. contents:: Topics

v1.0.0
======

Release Summary
---------------

This is the initial release of the cookscodeinc.source collection. Ansible roles for installing software from source.

Minor Changes
-------------

- Add Molecule role contract scenarios and opt-in disposable-target runtime tests.
- Add an explicit non-root OSX-KVM source checkout role.
- Connect source installers to the reconciled Autobuild role and provide role entry points.
- Expose existing Autobuild inputs through normal role-default precedence and argument specifications.
- Mirror validated Galaxy collection archives and checksums to GitHub Releases when enabled.
- Preview project documentation locally with Docker Compose and live reload.
- Reconcile shared development tooling, protected CLA storage, documentation, and Galaxy publication.
- Use the shared Cook's Code, Inc. spelling dictionary and align development dependencies with the collection template.

Breaking Changes / Porting Guide
--------------------------------

- Configure Emacs account tooling and credential management explicitly instead of using the missing Homelab roles.
- Use the cookscodeinc namespace and updated fully qualified collection names.

Bugfixes
--------

- Keep Ansible lint dependencies compatible with Python 3.11.
