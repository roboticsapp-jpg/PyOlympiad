import time
for i in range(11):
    print(f'\r\033[32m[{"█"*i}{"░"*(10-i)}] {i*10}%\033[0m', end='', flush=True)
    time.sleep(.15)
print('\nDone')
