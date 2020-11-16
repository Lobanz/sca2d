'''A very simple program that currently just parses an OpenSCAD file and dumps the
tree to the termianl.'''

import sys
from sca2d import ScadParser

def main():
    sp = ScadParser()
    with open(sys.argv[1], 'r') as file:
        tree = sp.parse(file.read())
    print(tree.pretty())

if __name__ == "__main__":
    main()