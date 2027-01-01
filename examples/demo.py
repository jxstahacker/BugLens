def parse_user_value(value):
    # Example findings for the BugLens demo.
    try:
        return eval(value)
    except:
        return None

print(parse_user_value("1 + 2"))
