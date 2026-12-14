import sys
print('Full name: ', end='', flush=True)
name = sys.stdin.readline().rstrip('\n')
city = input('City: ')
print('Hello', name, 'from', city)
