name = input('Full name: ')
student_id = input('Student ID: ')
width = max(36, len(name)+8, len(student_id)+8)
print('+'+'-'*width+'+')
print('|'+ 'STUDENT ID CARD'.center(width)+'|')
for label, value in [('Name', name), ('ID', student_id)]:
    print('|'+f'{label:6}: {value}'.ljust(width)+'|')
print('+'+'-'*width+'+')
