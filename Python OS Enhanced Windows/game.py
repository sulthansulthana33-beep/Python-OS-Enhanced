#creating a 8-bit cpu simulator in python
import sys
import os
from time import sleep

class CPU:
    def __init__(self):
        self.registers = [0] * 8  # 8 general-purpose registers
        self.memory = [0] * 256  # 256 bytes of memory
        self.ip = 0  # Instruction Pointer,
        self.running = False
        self.halted = False
        self.flags = {'Z': False, 'C': False}  # Zero and Carry flags
        self.instruction_set = {
            0x01: self.ADD,
            0x02: self.SUB,
            0x03: self.MOV,
            0x04: self.JMP,
            0x05: self.JZ,
            0x06: self.JNZ,
            0x07: self.HLT,
            0x08: self.LOAD,
            0x09: self.STORE,
            0x0A: self.INC,
            0x0B: self.DEC,
            0x0C: self.AND,
            0x0D: self.OR,
            0x0E: self.XOR,
            0x0F: self.NOT,
            0x10: self.SHL,
            0x11: self.SHR,
            0x12: self.CMP,
        }
        self.memory = [0] * 256  # Memory of the CPU, 256 bytes

    def load_program(self, program):
        for i in range(len(program)):
            self.memory[i] = program[i]
            print(f"Loaded instruction {program[i]:02X} at address {i:02X}")
            print("Program loaded successfully!")
            print("Loading complete!")
            print("Memory contents after loading:")
            for j in range(16):
                print(f"{self.memory[j]:02X} ", end="")
            print("\n")
            print("Press Enter to continue...")
            input()
            print("Continuing with the program execution...\n")
            print(f"Executing instruction at address {i:02X}: {program[i]:02X}")
            self.execute_instruction(program[i])
            print(f"Instruction executed successfully! Current value of register A: {self.register_A:02X}")
            print("\n")
            print("Press Enter to continue...")
            input()
            print("Continuing with the program execution...\n")
            print("Program execution complete!")
            print("Final memory contents after execution:")
            for j in range(16):
                print(f"{self.memory[j]:02X} ", end="") 
            print("\n")
            print("Press Enter to exit the program...")
            input()
            print("Exiting the program...\n")
            print("Thank you for using the CPU simulator. Goodbye!")
            break
        
        else:
            print("Program loaded successfully!")
            print("Loading complete!")
            print("Memory contents after loading:")
            for j in range(16):
                print(f"{self.memory[j]:02X} ", end="")
            print("\n")
            print("Press Enter to continue...")
            input()
            print("Continuing with the program execution...\n")
            self.running = True
            while self.running:
                instruction = self.memory[self.ip]
                print(f"Executing instruction at address {self.ip:02X}: {instruction:02X}")
                self.execute_instruction(instruction)
                self.ip += 1
                if self.halted:
                    break
                print("Press Enter to continue...")
                input()
                print("Continuing with the program execution...\n")
                print(f"Current memory contents after executing instruction at address {self.ip-1:02X}:")
                for j in range(16):
                    print(f"{self.memory[j]:02X} ", end="") 
                    print("\n")
                    print("Press Enter to continue...")
                    input()
                    print("Continuing with the program execution...\n")
                    print(f"Current registers after executing instruction at address {self.ip-1:02X}:")
                    for j in range(8):
                        print(f"R{j}: {self.registers[j]:02X} ", end="")
                    print("\n")
                    print("Press Enter to continue...")
                    input()
                    print("Continuing with the program execution...\n")
            else:
                print("Program execution complete!")
                print("Final memory contents after execution:")
                for j in range(16):
                    print(f"{self.memory[j]:02X} ", end="") 
                print("\n")
                print("Press Enter to exit the program...")
                input()
                print("Exiting the program...\n")
                print("Thank you for using the CPU simulator. Goodbye!")
#running the cpu simulator
if __name__ == "__main__":
    cpu = CPU()
    program = [
        0x03, 0x00, 0x05,  # MOV R0, 5
        0x03, 0x01, 0x03,  # MOV R1, 3
        0x01, 0x00, 0x01,  # ADD R0, R1
        0x07               # HLT
    ]
    cpu.load_program(program)
    cpu.run()







 





                                                                                     













