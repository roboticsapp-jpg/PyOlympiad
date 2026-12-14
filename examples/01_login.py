while True:
    pin = input('Enter PIN: ')
    if pin == '1234':
        print('\033[32mAccess granted\033[0m')
        break
    print('\033[31mTry again\033[0m')
