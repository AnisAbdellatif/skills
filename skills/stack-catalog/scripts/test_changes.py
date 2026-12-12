from changes import ver, active, migrating
assert ver("^16.1.0") == (16, 1) and ver("16") == ver("16.0") and ver("edition 2024") == (2024,)
assert ver("3.9") < ver("3.14") and ver("15.5.28") < ver("16")
c = {"since": "15.0", "until": "16.0"}
assert active(c, ver("15.3")) and not active(c, ver("16.0")) and not active(c, ver("14.9"))
assert migrating(c, ver("15"), ver("16")) and not migrating(c, ver("16"), ver("17"))
print("ok")
