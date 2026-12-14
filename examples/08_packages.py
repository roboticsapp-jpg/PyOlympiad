from tabulate import tabulate
from rich.console import Console
from rich.panel import Panel
from colorama import Fore, Style
print(tabulate([['Rahul', 95], ['Priya', 87]], headers=['Name', 'Marks'], tablefmt='grid'))
Console(force_terminal=True, width=40).print(Panel('[green]PASS[/green]'))
print(Fore.CYAN + 'Color test' + Style.RESET_ALL)
