class Memoria:
    def __init__(self, tamanho=1024*1024):
        self.dados = bytearray(tamanho)

    def read_u8(self, endereco):
        return self.dados[endereco]

    def read_u16(self, endereco):
        return int.from_bytes(self.dados[endereco:endereco+2], 'little')

    def read_u32(self, endereco):
        return int.from_bytes(self.dados[endereco:endereco+4], 'little')

    def write_u8(self, endereco, valor):
        self.dados[endereco] = valor & 0xFF

    def write_u16(self, endereco, valor):
        self.dados[endereco:endereco+2] = valor.to_bytes(2, 'little')

    def write_u32(self, endereco, valor):
        self.dados[endereco:endereco+4] = valor.to_bytes(4, 'little')

    def carregar_programa(self, programa, base=0):
        for i, byte in enumerate(programa):
            off = base + i*4
            self.dados[off:off+4] = (byte & 0xFFFFFFFF).to_bytes(4, 'little')

    def dump_ascii(self, inicio=0, fim=None):
        if fim is None:
            fim = len(self.dados)
        texto = ''.join(chr(b) if 32 <= b < 127 else '.' for b in self.dados[inicio:fim])
        print(texto)
