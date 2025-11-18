from cache import Cache

class MMU:
    def __init__(self, memoria):
        self.memoria = memoria
        self.cache = Cache(self.memoria)

    def read_u32(self, endereco):
        return self.cache.read_u32(endereco)

    def write_u32(self, endereco, val):
        self.cache.write_u32(endereco, val)

    def read_u8(self, endereco):
        word = self.read_u32(endereco & ~3)
        offset = endereco % 4
        return (word >> (8 * offset)) & 0xFF

    def write_u8(self, endereco, val):
        word_endereco = endereco & ~3
        word = self.read_u32(word_endereco)
        offset = endereco % 4
        mask = 0xFFFFFFFF ^ (0xFF << (offset * 8))
        new_word = (word & mask) | ((val & 0xFF) << (offset * 8))
        self.write_u32(word_endereco, new_word)

    def read_u16(self, endereco):
        word = self.read_u32(endereco & ~3)
        offset = endereco % 4
        if offset == 3:
            b0 = (word >> 24) & 0xFF
            b1 = self.read_u8(endereco + 1)
            return b0 | (b1 << 8)
        return (word >> (8 * offset)) & 0xFFFF

    def write_u16(self, endereco, val):
        word_endereco = endereco & ~3
        word = self.read_u32(word_endereco)
        offset = endereco % 4
        mask = 0xFFFF << (offset * 8)
        new_word = (word & ~mask) | ((val & 0xFFFF) << (offset * 8))
        self.write_u32(word_endereco, new_word)

    def tick_io(self):
        if hasattr(self.memoria, "tick_io"):
            self.memoria.tick_io()