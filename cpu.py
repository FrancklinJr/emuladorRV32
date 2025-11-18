from dataclasses import dataclass, field
import keyboard
import time
import msvcrt

def sext(valor: int, bits: int) -> int:
    mascara = (1 << bits) - 1
    valor &= mascara
    sinal = 1 << (bits - 1)
    return (valor ^ sinal) - sinal

def u32(x: int) -> int:
    return x & 0xFFFFFFFF

OPCODES = {
    'LUI': 0b0110111,
    'AUIPC': 0b0010111,
    'JAL': 0b1101111,
    'JALR': 0b1100111,
    'BRANCH': 0b1100011,
    'LOAD': 0b0000011,
    'STORE': 0b0100011,
    'OP_IMM': 0b0010011,
    'OP': 0b0110011,
    'SYSTEM': 0b1110011,
}

@dataclass
class CPU:
    bus: any
    pc: int = 0
    x: list = field(default_factory=lambda: [0]*32)
    halted: bool = False
    trace: bool = False
    ciclos: int = 0
    instrucoes: int = 0
    interrupt_flag: bool = False
    handler_endereco: int = 0x100
    ret_endereco: int | None = None
    pausado: bool = False
    _last_toggle_ms: float = field(default=0.0, init=False, repr=False)
    _debounce_ms: int = 200

    @staticmethod
    def bits(x, hi, lo): return (x >> lo) & ((1 << (hi - lo + 1)) - 1)
    def imm_I(self, instrucao): return sext(self.bits(instrucao, 31, 20), 12)
    def imm_S(self, instrucao): return sext((self.bits(instrucao, 31, 25) << 5) | self.bits(instrucao, 11, 7), 12)
    def imm_B(self, instrucao):
        b12 = self.bits(instrucao, 31, 31) << 12
        b11 = self.bits(instrucao, 7, 7) << 11
        b10_5 = self.bits(instrucao, 30, 25) << 5
        b4_1 = self.bits(instrucao, 11, 8) << 1
        return sext(b12 | b11 | b10_5 | b4_1, 13)
    def imm_U(self, instrucao): return self.bits(instrucao, 31, 12) << 12
    def imm_J(self, instrucao):
        j20 = self.bits(instrucao, 31, 31) << 20
        j10_1 = self.bits(instrucao, 30, 21) << 1
        j11 = self.bits(instrucao, 20, 20) << 11
        j19_12 = self.bits(instrucao, 19, 12) << 12
        return sext(j20 | j19_12 | j11 | j10_1, 21)

    def fetch_u32(self, endereco):
        return self.bus.read_u32(endereco)


    def fetch(self):
        instrucao = self.fetch_u32(self.pc)
        return instrucao

    def step(self):
        if self.halted: return
        pc0 = self.pc
        instrucao = self.fetch()
        self.pc = u32(self.pc + 4)

        opcode = instrucao & 0x7F
        rd = self.bits(instrucao, 11, 7)
        funct3 = self.bits(instrucao, 14, 12)
        rs1 = self.bits(instrucao, 19, 15)
        rs2 = self.bits(instrucao, 24, 20)
        funct7 = self.bits(instrucao, 31, 25)

        def log(msg):
            if self.trace: print(f"PC=0x{pc0:08X} INSTR=0x{instrucao:08X} {msg}")

        if opcode == OPCODES['LUI']:
            self.registradores(rd, self.imm_U(instrucao))
            self.ciclos += 1
            log(f"LUI x{rd}, {self.imm_U(instrucao):#x}")

        elif opcode == OPCODES['AUIPC']:
            imm = self.imm_U(instrucao)
            self.registradores(rd, u32(pc0 + imm))
            self.ciclos += 1
            log(f"AUIPC x{rd}, {imm:#x}")

        elif opcode == OPCODES['JAL']:
            imm = self.imm_J(instrucao)
            self.registradores(rd, self.pc)
            self.pc = u32(pc0 + imm)
            self.ciclos += 3
            log(f"JAL x{rd}, {imm:+d}")

        elif opcode == OPCODES['JALR']:
            imm = self.imm_I(instrucao)
            t = u32((self.x[rs1] + imm) & ~1)
            self.registradores(rd, self.pc)
            self.pc = t
            self.ciclos += 3
            log(f"JALR  x{rd}, {imm:+d}(x{rs1})")

        elif opcode == OPCODES['BRANCH']:
            imm = self.imm_B(instrucao)
            a, b = self.x[rs1], self.x[rs2]
            take = False
            if funct3 == 0b000: take = (a == b)
            elif funct3 == 0b001: take = (a != b)
            elif funct3 == 0b100: take = sext(a,32) < sext(b,32)
            elif funct3 == 0b101: take = sext(a,32) >= sext(b,32)
            elif funct3 == 0b110: take = a < b
            elif funct3 == 0b111: take = a >= b
            else: raise NotImplementedError("BRANCH funct3")
            if take: self.pc = u32(pc0 + imm)
            self.ciclos += 3
            log(f"BRANCH f3={funct3} imm={imm:+d} take={take}")

        elif opcode == OPCODES['LOAD']:
            imm = self.imm_I(instrucao)
            endereco = u32(self.x[rs1] + imm)
            if funct3 == 0b000: val = sext(self.bus.read_u8(endereco), 8)
            elif funct3 == 0b001: val = sext(self.bus.read_u16(endereco), 16)
            elif funct3 == 0b010: val = self.bus.read_u32(endereco)
            elif funct3 == 0b100: val = self.bus.read_u8(endereco)
            elif funct3 == 0b101: val = self.bus.read_u16(endereco)
            else: raise NotImplementedError("LOAD funct3")
            self.registradores(rd, val)
            self.ciclos += 2
            log(f"LOAD x{rd} <- mem[{endereco:#x}]")

        elif opcode == OPCODES['STORE']:
            imm = self.imm_S(instrucao)
            endereco = u32(self.x[rs1] + imm)
            val = self.x[rs2]
            if funct3 == 0b000: self.bus.write_u8(endereco, val)
            elif funct3 == 0b001: self.bus.write_u16(endereco, val)
            elif funct3 == 0b010: self.bus.write_u32(endereco, val)
            else: raise NotImplementedError("STORE funct3")
            self.ciclos += 2
            log(f"STORE mem[{endereco:#x}] <- x{rs2}")


        elif opcode == OPCODES['OP_IMM']:
            imm = self.imm_I(instrucao)
            shamt = rs2

            if funct3 == 0b000: val = u32(self.x[rs1] + imm)
            elif funct3 == 0b010: val = 1 if sext(self.x[rs1], 32) < sext(imm, 32) else 0
            elif funct3 == 0b011: val = 1 if self.x[rs1] < u32(imm) else 0
            elif funct3 == 0b100: val = self.x[rs1] ^ u32(imm)
            elif funct3 == 0b110: val = self.x[rs1] | u32(imm)
            elif funct3 == 0b111: val = self.x[rs1] & u32(imm)
            elif funct3 == 0b001: val = u32(self.x[rs1] << (shamt & 31))
            elif funct3 == 0b101:
                if funct7 == 0b0000000: val = u32(self.x[rs1] >> (shamt & 31))
                elif funct7 == 0b0100000: val = u32(sext(self.x[rs1], 32) >> (shamt & 31))
                else: raise NotImplementedError("OP-IMM shift funct7")
            else: raise NotImplementedError("OP-IMM funct3")
            self.registradores(rd, val)
            self.ciclos += 1
            log(f"OP-IMM x{rd} = {val:#x}")

        elif opcode == OPCODES['OP']:
            a, b = self.x[rs1], self.x[rs2]
            if funct3 == 0b000:
                if funct7 == 0b0000000: val = u32(a + b)
                elif funct7 == 0b0100000: val = u32(a - b)
                else: raise NotImplementedError("ADD/SUB funct7")
            elif funct3 == 0b001: val = u32(a << (b & 31))
            elif funct3 == 0b010: val = 1 if sext(a, 32) < sext(b, 32) else 0
            elif funct3 == 0b011: val = 1 if a < b else 0
            elif funct3 == 0b100: val = a ^ b
            elif funct3 == 0b101:
                if funct7 == 0b0000000: val = u32(a >> (b & 31))
                elif funct7 == 0b0100000: val = u32(sext(a, 32) >> (b & 31))
                else: raise NotImplementedError("SRL/SRA funct7")
            elif funct3 == 0b110: val = a | b
            elif funct3 == 0b111: val = a & b
            else: raise NotImplementedError("OP funct3")
            self.registradores(rd, val)
            self.ciclos += 1
            log(f"OP x{rd} = {val:#x}")

        elif opcode == OPCODES['SYSTEM']:
            imm12 = self.bits(instrucao, 31, 20)
            if imm12 == 0:
                if self.interrupt_flag:
                    print("Retornando de interrupção")
                    self.pc = self.ret_endereco if self.ret_endereco is not None else self.pc
                    self.interrupt_flag = False
                    return
                else:
                    self.halted = True
                    self.ciclos += 1
                    log("ECALL -> halt")
            elif imm12 == 1:
                self.halted = True
                log("EBREAK -> halt")
            else:
                raise NotImplementedError("SYSTEM/CSR")

        else:
            raise NotImplementedError("Opcode não implementado")

        self.x[0] = 0
        self.instrucoes += 1

    def registradores(self, rd, valor):
        if rd != 0:
            self.x[rd] = u32(valor)

    def _key_pressionada(self) -> str | None:
        if msvcrt.kbhit():
            ch = msvcrt.getch()
            if ch in (b'\x00',b'\xe0'):
                if msvcrt.kbhit():
                    msvcrt.getch()
                return None
            try:
                return ch.decode('utf-8').lower()
            except Exception:
                return None
        return None

    def _debounce(self) -> bool:
        now_ms = time.time() * 1000.0
        if now_ms - self._last_toggle_ms > self._debounce_ms:
            self._last_toggle_ms = now_ms
            return True
        return False


    def run(self, max_steps=10_000_000):
        steps = 0
        print("Controles: P = pausar/continuar; N = step; Q = IRQ; ESC = sair;")
        while not self.halted and steps < max_steps:

            key = self._key_pressionada()
            if key:
                print("Tecla pressionada")
            if key:
                if key == 'p' and self._debounce():
                    self.pausado = not self.pausado
                    print(("\n Pausado" if self.pausado else "\n Continuando"))
                    if self.pausado:
                        print(f"Pausa PC=0x{self.pc:08X} | x1={self.x[1]} x2={self.x[2]} x3{self.x[3]}")
                elif key == 'n' and self.pausado:
                    self.step()
                    if hasattr(self.bus, 'tick_io'):
                        self.bus.tick_io()
                    steps += 1
                    time.sleep(0.01)
                    continue
                elif key == 'q':
                    if not self.interrupt_flag:
                        print("\n Interrupção (Q)!")
                        self.ret_endereco = self.pc - 4
                        self.interrupt_flag = True
                        self.pc = self.handler_endereco
                elif key == '\x1b':
                    print("\n Encerrando")
                    self.halted = True
                    break
            if self.pausado:
                time.sleep(0.02)
                continue

            self.step()
            if hasattr(self.bus, 'tick_io'):
                self.bus.tick_io()
            steps += 1
            time.sleep(0.5)
        if hasattr(self, "ciclos") and hasattr(self, "instrucoes"):
            print(f"\nCiclos: {self.ciclos}")
            print(f"Instruções: {self.instrucoes}")
            if self.instrucoes:
                print(f"CPI: {self.ciclos / self.instrucoes:.2f}")
        return steps