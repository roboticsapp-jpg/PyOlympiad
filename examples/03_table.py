rows = [('Arduino', 25), ('ESP32', 4), ('IR sensor', 0)]
print('STOCK REPORT'.center(40))
print('┌' + '─'*22 + '┬' + '─'*15 + '┐')
for name, qty in rows:
    color = 32 if qty > 5 else 33 if qty else 31
    print(f'│{name:<22}│\033[{color}m{qty:>15}\033[0m│')
print('└' + '─'*22 + '┴' + '─'*15 + '┘')
