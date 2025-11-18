from cpu import CPU
from memoria import Memoria
from barramento import Barramento
from io_device import IODevice
from mmu import MMU


if __name__ == "__main__":
    ram = Memoria()
    vram = Memoria(64 * 1024)
    io = IODevice(vram)
    barramento = Barramento(ram, vram, io)
    bus = MMU(barramento)
    cpu = CPU(bus, trace=True)

    programa = [
        0x08000513,  # addi x10,x0,0x80
        0x00C51513,  # slli x10,x10,12
        0x00500093,  # addi x1,x0,5
        0x00A00113,  # addi x2,x0,10
        0x002081B3,  # add x3,x1,x2
        0x40110233,  # sub x4,x2,x1
        0x0020A2B3,  # and x5,x1,x2
        0x0020C333,  # xor x6,x1,x2
        0x0020E3B3,  # or x7,x1,x2
        0x0061C463,  # beq x3,x6,label_equal (+8)
        0x04600413,  # addi x8,x0,70 ('F')
        0x0040006F,  # jal x0,label_next (+4)
        0x04F00413,  # addi x8,x0,79 ('O') label_equal:
        0x04B00493,  # addi x9,x0,75 ('K')
        0x00852023,  # sw x8,0(x10)
        0x00952223,  # sw x9,4(x10)
        0x00B52503,  # lw x11,0(x10)
        0x00C52583,  # lw x12,4(x10)
        0x00B52623,  # sw x11,8(x10)
        0x00C52823,  # sw x12,12(x10)
        0x00000073,  # ecall
    ]

    handler = [
        0x04F00513,  # addi x10,x0,79 ('O')
        0x00A52023,  # sw x10,0(x10)
        0x00000073,  # ecall para retornar da interrupção
    ]

    ram.carregar_programa(handler, 0x100)
    ram.carregar_programa(programa, 0)
    cpu.run()

    print(f"\nCache hits: {bus.cache.hits}")
    print(f"Cache misses: {bus.cache.misses}")
    total = bus.cache.hits + bus.cache.misses
    if total > 0:
        print(f"Eficiência da cache: {bus.cache.hits / total:.2%}")

    print("Estado final dos registradores:")
    for i, val in enumerate(cpu.x):
        if val != 0:
            print(f"x{i}: {val}")

    print("\nConteúdo da memória RAM[0:16]:", list(ram.dados[:16]))
    print("\nConteúdo da VRAM (ASCII):")
    vram.dump_ascii(0, 64)