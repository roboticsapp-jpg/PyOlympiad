while True:
    try:
        n = int(input('Enter integer: '))
        print('Result:', 100/n)
        break
    except (ValueError, ZeroDivisionError) as e:
        print('Retry:', e)
