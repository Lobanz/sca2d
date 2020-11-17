'''The entry point for SCA2D. This file runs when you run `sca2d` in terminal'''

import sys
from sca2d import Analyser

def main():
    '''
    creates a sca2d analyser and then analyses the input file. Printing
    analysis to the screen
    '''
    analyser = Analyser()
    parsed = analyser.analyse_file(sys.argv[1])
    if parsed:
        exit(0)
    else:
        exit(1)

if __name__ == "__main__":
    main()
