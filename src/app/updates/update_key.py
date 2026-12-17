"""Public half of the owner's key that signs releases (RSA modulus, big-endian hex).

Written by scripts/new_update_key.ps1. The private half is the GitHub secret UPDATE_SIGNING_KEY plus
the owner's backup file. Installed apps trust only the key they were built with: after a change they
cannot install the next update themselves, and users have to download it once by hand.
"""

UPDATE_KEY_MODULUS = ""
