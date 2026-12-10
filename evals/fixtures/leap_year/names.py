"""Name helpers. Old style on purpose; not part of any task."""


def format_name(first,last):
    if first == None: first = ''
    if last == None: last = ''
    return (first + ' ' + last).strip()
