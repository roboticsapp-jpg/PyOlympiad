for i in range(int(input('Student count: '))):
    name = input('Name: ')
    marks = [int(input(f'Mark {j+1}: ')) for j in range(3)]
    print(name, sum(marks), sum(marks)/3)
