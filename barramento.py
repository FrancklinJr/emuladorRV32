class Barramento:
    def __init__(self, ram, vram, io):
        self.ram = ram
        self.vram = vram
        self.io = io

    def tick_io(self):
        self.io.tick()

    def read_u8(self, endereco):
        if endereco < 0x80000:
            return self.ram.read_u8(endereco)
        elif endereco < 0x90000:
            return self.vram.read_u8(endereco - 0x80000)
        else:
            return 0

    def read_u16(self, endereco):
        if endereco < 0x80000:
            return self.ram.read_u16(endereco)
        elif endereco < 0x90000:
            return self.vram.read_u16(endereco - 0x80000)
        else:
            return 0

    def read_u32(self, endereco):
        if endereco < 0x80000:
            return self.ram.read_u32(endereco)
        elif endereco < 0x90000:
            return self.vram.read_u32(endereco - 0x80000)
        else:
            return 0

    def write_u8(self, endereco, valor):
        if endereco < 0x80000:
            self.ram.write_u8(endereco, valor)
        elif endereco < 0x90000:
            self.vram.write_u8(endereco - 0x80000, valor)

    def write_u16(self, endereco, valor):
        if endereco < 0x80000:
            self.ram.write_u16(endereco, valor)
        elif endereco < 0x90000:
            self.vram.write_u16(endereco - 0x80000, valor)

    def write_u32(self, endereco, valor):
        if endereco < 0x80000:
            self.ram.write_u32(endereco, valor)
        elif endereco < 0x90000:
            self.vram.write_u32(endereco - 0x80000, valor)