pub const VERSION: u32 = 1;
pub const REGISTER_COUNT: usize = 16;
pub const MAX_INSTRUCTIONS: usize = 64;
pub const WIRE_HEADER_SIZE: usize = 12;
pub const WIRE_INSTRUCTION_SIZE: usize = 20;
pub const WIRE_MAX_SIZE: usize =
    WIRE_HEADER_SIZE + MAX_INSTRUCTIONS * WIRE_INSTRUCTION_SIZE;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum Opcode {
    ConstI32 = 1,
    AddI32 = 2,
    SubI32 = 3,
    MulI32 = 4,
    MoveI32 = 5,
    ReturnI32 = 6,
}

impl TryFrom<u32> for Opcode {
    type Error = Error;

    fn try_from(value: u32) -> Result<Self, Self::Error> {
        match value {
            1 => Ok(Self::ConstI32),
            2 => Ok(Self::AddI32),
            3 => Ok(Self::SubI32),
            4 => Ok(Self::MulI32),
            5 => Ok(Self::MoveI32),
            6 => Ok(Self::ReturnI32),
            _ => Err(Error::Invalid),
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Instruction {
    pub opcode: Opcode,
    pub destination: u32,
    pub source_a: u32,
    pub source_b: u32,
    pub immediate: i32,
}

impl Instruction {
    pub const fn new(
        opcode: Opcode,
        destination: u32,
        source_a: u32,
        source_b: u32,
        immediate: i32,
    ) -> Self {
        Self {
            opcode,
            destination,
            source_a,
            source_b,
            immediate,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    Invalid,
    Capacity,
    BufferTooSmall,
    VersionUnsupported,
    Overflow,
}

impl core::fmt::Display for Error {
    fn fmt(&self, formatter: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        let message = match self {
            Self::Invalid => "invalid Machine IR program or wire data",
            Self::Capacity => "Machine IR instruction capacity exceeded",
            Self::BufferTooSmall => "Machine IR output buffer is too small",
            Self::VersionUnsupported => "unsupported Machine IR version",
            Self::Overflow => "signed 32-bit Machine IR arithmetic overflow",
        };
        formatter.write_str(message)
    }
}

impl std::error::Error for Error {}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Program {
    version: u32,
    instruction_count: usize,
    instructions: [Instruction; MAX_INSTRUCTIONS],
}

impl Program {
    pub const fn new() -> Self {
        Self {
            version: VERSION,
            instruction_count: 0,
            instructions: [Instruction::new(Opcode::ConstI32, 0, 0, 0, 0);
                MAX_INSTRUCTIONS],
        }
    }

    pub const fn len(&self) -> usize {
        self.instruction_count
    }

    pub const fn is_empty(&self) -> bool {
        self.instruction_count == 0
    }

    pub fn push(&mut self, instruction: Instruction) -> Result<(), Error> {
        if self.version != VERSION || self.instruction_count > MAX_INSTRUCTIONS {
            return Err(Error::Invalid);
        }
        if self.instruction_count == MAX_INSTRUCTIONS {
            return Err(Error::Capacity);
        }
        self.instructions[self.instruction_count] = instruction;
        self.instruction_count += 1;
        Ok(())
    }

    pub fn validate(&self) -> Result<(), Error> {
        if self.version != VERSION
            || self.instruction_count == 0
            || self.instruction_count > MAX_INSTRUCTIONS
        {
            return Err(Error::Invalid);
        }

        let mut initialized = [false; REGISTER_COUNT];
        for (index, instruction) in
            self.instructions[..self.instruction_count].iter().enumerate()
        {
            let last = index + 1 == self.instruction_count;
            match instruction.opcode {
                Opcode::ConstI32 => {
                    if !valid_register(instruction.destination)
                        || instruction.source_a != 0
                        || instruction.source_b != 0
                    {
                        return Err(Error::Invalid);
                    }
                    initialized[instruction.destination as usize] = true;
                }
                Opcode::AddI32 | Opcode::SubI32 | Opcode::MulI32 => {
                    if !valid_register(instruction.destination)
                        || !valid_register(instruction.source_a)
                        || !valid_register(instruction.source_b)
                        || instruction.immediate != 0
                        || !initialized[instruction.source_a as usize]
                        || !initialized[instruction.source_b as usize]
                    {
                        return Err(Error::Invalid);
                    }
                    initialized[instruction.destination as usize] = true;
                }
                Opcode::MoveI32 => {
                    if !valid_register(instruction.destination)
                        || !valid_register(instruction.source_a)
                        || instruction.source_b != 0
                        || instruction.immediate != 0
                        || !initialized[instruction.source_a as usize]
                    {
                        return Err(Error::Invalid);
                    }
                    initialized[instruction.destination as usize] = true;
                }
                Opcode::ReturnI32 => {
                    if !last
                        || instruction.destination != 0
                        || !valid_register(instruction.source_a)
                        || instruction.source_b != 0
                        || instruction.immediate != 0
                        || !initialized[instruction.source_a as usize]
                    {
                        return Err(Error::Invalid);
                    }
                }
            }
        }

        if self.instructions[self.instruction_count - 1].opcode == Opcode::ReturnI32 {
            Ok(())
        } else {
            Err(Error::Invalid)
        }
    }

    pub fn execute(&self) -> Result<i32, Error> {
        self.validate()?;
        let mut registers = [0i32; REGISTER_COUNT];
        for instruction in &self.instructions[..self.instruction_count] {
            match instruction.opcode {
                Opcode::ConstI32 => {
                    registers[instruction.destination as usize] = instruction.immediate;
                }
                Opcode::AddI32 => {
                    registers[instruction.destination as usize] = registers
                        [instruction.source_a as usize]
                        .checked_add(registers[instruction.source_b as usize])
                        .ok_or(Error::Overflow)?;
                }
                Opcode::SubI32 => {
                    registers[instruction.destination as usize] = registers
                        [instruction.source_a as usize]
                        .checked_sub(registers[instruction.source_b as usize])
                        .ok_or(Error::Overflow)?;
                }
                Opcode::MulI32 => {
                    registers[instruction.destination as usize] = registers
                        [instruction.source_a as usize]
                        .checked_mul(registers[instruction.source_b as usize])
                        .ok_or(Error::Overflow)?;
                }
                Opcode::MoveI32 => {
                    registers[instruction.destination as usize] =
                        registers[instruction.source_a as usize];
                }
                Opcode::ReturnI32 => return Ok(registers[instruction.source_a as usize]),
            }
        }
        Err(Error::Invalid)
    }

    pub fn encode(&self, output: &mut [u8]) -> Result<usize, Error> {
        self.validate()?;
        let required = WIRE_HEADER_SIZE + self.instruction_count * WIRE_INSTRUCTION_SIZE;
        if output.len() < required {
            return Err(Error::BufferTooSmall);
        }

        output[..4].copy_from_slice(b"QMIR");
        output[4..8].copy_from_slice(&self.version.to_le_bytes());
        output[8..12].copy_from_slice(&(self.instruction_count as u32).to_le_bytes());
        let mut offset = WIRE_HEADER_SIZE;
        for instruction in &self.instructions[..self.instruction_count] {
            for value in [
                instruction.opcode as u32,
                instruction.destination,
                instruction.source_a,
                instruction.source_b,
            ] {
                output[offset..offset + 4].copy_from_slice(&value.to_le_bytes());
                offset += 4;
            }
            output[offset..offset + 4].copy_from_slice(&instruction.immediate.to_le_bytes());
            offset += 4;
        }
        Ok(required)
    }

    pub fn decode(input: &[u8]) -> Result<Self, Error> {
        if input.len() < WIRE_HEADER_SIZE || &input[..4] != b"QMIR" {
            return Err(Error::Invalid);
        }
        let version = read_u32(&input[4..8]);
        if version != VERSION {
            return Err(Error::VersionUnsupported);
        }
        let count = read_u32(&input[8..12]) as usize;
        if count == 0 || count > MAX_INSTRUCTIONS {
            return Err(Error::Invalid);
        }
        let required = WIRE_HEADER_SIZE + count * WIRE_INSTRUCTION_SIZE;
        if input.len() != required {
            return Err(Error::Invalid);
        }

        let mut program = Self::new();
        let mut offset = WIRE_HEADER_SIZE;
        for _ in 0..count {
            let opcode = Opcode::try_from(read_u32(&input[offset..offset + 4]))?;
            let destination = read_u32(&input[offset + 4..offset + 8]);
            let source_a = read_u32(&input[offset + 8..offset + 12]);
            let source_b = read_u32(&input[offset + 12..offset + 16]);
            let immediate = i32::from_le_bytes([
                input[offset + 16],
                input[offset + 17],
                input[offset + 18],
                input[offset + 19],
            ]);
            program.push(Instruction::new(
                opcode,
                destination,
                source_a,
                source_b,
                immediate,
            ))?;
            offset += WIRE_INSTRUCTION_SIZE;
        }
        program.validate()?;
        Ok(program)
    }
}

impl Default for Program {
    fn default() -> Self {
        Self::new()
    }
}

const fn valid_register(register: u32) -> bool {
    register < REGISTER_COUNT as u32
}

fn read_u32(input: &[u8]) -> u32 {
    u32::from_le_bytes([input[0], input[1], input[2], input[3]])
}

#[cfg(test)]
mod tests {
    use super::{Error, Instruction, Opcode, Program, MAX_INSTRUCTIONS, WIRE_MAX_SIZE};

    fn sample_program() -> Program {
        let mut program = Program::new();
        for instruction in [
            Instruction::new(Opcode::ConstI32, 0, 0, 0, 40),
            Instruction::new(Opcode::ConstI32, 1, 0, 0, 2),
            Instruction::new(Opcode::AddI32, 2, 0, 1, 0),
            Instruction::new(Opcode::ReturnI32, 0, 2, 0, 0),
        ] {
            program.push(instruction).unwrap();
        }
        program
    }

    #[test]
    fn rust_frontend_encodes_the_qmir_v1_contract() {
        let program = sample_program();
        assert_eq!(program.execute(), Ok(42));
        let mut wire = [0u8; WIRE_MAX_SIZE];
        let written = program.encode(&mut wire).unwrap();
        assert_eq!(&wire[..12], b"QMIR\x01\0\0\0\x04\0\0\0");
        assert_eq!(written, 12 + 4 * 20);
        assert_eq!(Program::decode(&wire[..written]).unwrap(), program);
        assert_eq!(Program::decode(&wire[..written]).unwrap().execute(), Ok(42));
    }

    #[test]
    fn arithmetic_overflow_is_explicit() {
        let mut program = Program::new();
        for instruction in [
            Instruction::new(Opcode::ConstI32, 0, 0, 0, i32::MAX),
            Instruction::new(Opcode::ConstI32, 1, 0, 0, 1),
            Instruction::new(Opcode::AddI32, 2, 0, 1, 0),
            Instruction::new(Opcode::ReturnI32, 0, 2, 0, 0),
        ] {
            program.push(instruction).unwrap();
        }
        assert_eq!(program.execute(), Err(Error::Overflow));
    }

    #[test]
    fn arithmetic_opcodes_and_move_execute() {
        let mut program = Program::new();
        for instruction in [
            Instruction::new(Opcode::ConstI32, 0, 0, 0, 4),
            Instruction::new(Opcode::ConstI32, 1, 0, 0, 6),
            Instruction::new(Opcode::MulI32, 2, 0, 1, 0),
            Instruction::new(Opcode::ConstI32, 3, 0, 0, 2),
            Instruction::new(Opcode::SubI32, 4, 2, 3, 0),
            Instruction::new(Opcode::MoveI32, 5, 4, 0, 0),
            Instruction::new(Opcode::ReturnI32, 0, 5, 0, 0),
        ] {
            program.push(instruction).unwrap();
        }
        assert_eq!(program.execute(), Ok(22));
    }

    #[test]
    fn invalid_register_use_and_missing_return_are_rejected() {
        let mut program = Program::new();
        program
            .push(Instruction::new(Opcode::AddI32, 0, 1, 2, 0))
            .unwrap();
        assert_eq!(program.validate(), Err(Error::Invalid));
        assert_eq!(Program::new().validate(), Err(Error::Invalid));
    }

    #[test]
    fn capacity_and_short_output_are_bounded() {
        let mut program = Program::new();
        for index in 0..MAX_INSTRUCTIONS - 1 {
            let instruction = if index == 0 {
                Instruction::new(Opcode::ConstI32, 0, 0, 0, 1)
            } else {
                Instruction::new(Opcode::MoveI32, 0, 0, 0, 0)
            };
            program.push(instruction).unwrap();
        }
        program
            .push(Instruction::new(Opcode::ReturnI32, 0, 0, 0, 0))
            .unwrap();
        assert_eq!(
            program.push(Instruction::new(Opcode::MoveI32, 0, 0, 0, 0)),
            Err(Error::Capacity)
        );
        let mut short = [0xa5; 12];
        assert_eq!(program.encode(&mut short), Err(Error::BufferTooSmall));
        assert_eq!(short, [0xa5; 12]);
    }

    #[test]
    fn decoder_refuses_unknown_versions_and_trailing_bytes() {
        let program = sample_program();
        let mut wire = [0u8; WIRE_MAX_SIZE];
        let written = program.encode(&mut wire).unwrap();

        wire[4] = 2;
        assert_eq!(
            Program::decode(&wire[..written]),
            Err(Error::VersionUnsupported)
        );
        wire[4] = 1;
        assert_eq!(
            Program::decode(&wire[..written + 1]),
            Err(Error::Invalid)
        );
    }
}
