class CacheLine:
    def __init__(self):
        self.valid = False
        self.tag = None
        self.data = [0] * 4

class Cache:
    def __init__(self, memoria, linhas=256):
        self.memoria = memoria
        self.linhas = [CacheLine() for _ in range(linhas)]
        self.hits = 0
        self.misses = 0

    def _index_tag(self, endereco):
        bloco = endereco // 4
        index = bloco % len(self.linhas)
        tag = bloco // len(self.linhas)
        return index, tag

    def read_u32(self, endereco):
        index, tag = self._index_tag(endereco)
        linha = self.linhas[index]
        if linha.valid and linha.tag == tag:
            self.hits += 1
            return int.from_bytes(bytes(linha.data), 'little')
        else:
            self.misses += 1
            val = self.memoria.read_u32(endereco)
            linha.data = list(val.to_bytes(4, 'little'))
            linha.tag = tag
            linha.valid = True
            return val

    def write_u32(self, endereco, valor):
        index, tag = self._index_tag(endereco)
        linha = self.linhas[index]
        self.memoria.write_u32(endereco, valor)
        linha.data = list(valor.to_bytes(4, 'little'))
        linha.valid = True
        linha.tag = tag