
-- ==========================================
-- SISTEMA DE CONTROLE DE MANUTENÇÃO AUTOMOTIVA
-- Banco: MariaDB
-- ==========================================

CREATE TABLE IF NOT EXISTS veiculos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    apelido VARCHAR(100),
    marca VARCHAR(60) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    ano_fabricacao SMALLINT,
    ano_modelo SMALLINT,
    placa VARCHAR(10) UNIQUE,
    combustivel VARCHAR(30),
    motorizacao VARCHAR(50),
    km_atual INT DEFAULT 0,
    observacoes TEXT,
    ativo BOOLEAN DEFAULT TRUE,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS manutencoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    veiculo_id INT NOT NULL,
    data_manutencao DATE NOT NULL,
    quilometragem INT NOT NULL,
    tipo VARCHAR(40) NOT NULL,
    descricao TEXT NOT NULL,
    oficina VARCHAR(150),
    valor_mao_obra DECIMAL(10,2) DEFAULT 0,
    observacoes TEXT,
    proxima_data DATE,
    proxima_km INT,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_manutencao_veiculo
        FOREIGN KEY (veiculo_id)
        REFERENCES veiculos(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pecas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    marca VARCHAR(100),
    codigo VARCHAR(80),
    unidade VARCHAR(20) DEFAULT 'unidade'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS manutencao_pecas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    manutencao_id INT NOT NULL,
    peca_id INT NOT NULL,
    quantidade DECIMAL(10,2) DEFAULT 1,
    valor_unitario DECIMAL(10,2) DEFAULT 0,

    CONSTRAINT fk_mp_manutencao
        FOREIGN KEY (manutencao_id)
        REFERENCES manutencoes(id),

    CONSTRAINT fk_mp_peca
        FOREIGN KEY (peca_id)
        REFERENCES pecas(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS despesas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    veiculo_id INT NOT NULL,
    manutencao_id INT,
    data_despesa DATE NOT NULL,
    categoria VARCHAR(60) NOT NULL,
    descricao VARCHAR(255),
    valor DECIMAL(10,2) NOT NULL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_despesa_veiculo
        FOREIGN KEY (veiculo_id)
        REFERENCES veiculos(id),

    CONSTRAINT fk_despesa_manutencao
        FOREIGN KEY (manutencao_id)
        REFERENCES manutencoes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS lembretes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    veiculo_id INT NOT NULL,
    manutencao_id INT,
    descricao VARCHAR(255) NOT NULL,
    data_prevista DATE,
    km_prevista INT,
    status VARCHAR(20) DEFAULT 'Pendente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_lembrete_veiculo
        FOREIGN KEY (veiculo_id)
        REFERENCES veiculos(id),

    CONSTRAINT fk_lembrete_manutencao
        FOREIGN KEY (manutencao_id)
        REFERENCES manutencoes(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
