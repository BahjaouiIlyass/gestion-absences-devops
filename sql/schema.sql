CREATE TABLE IF NOT EXISTS administrateur (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  login         VARCHAR(50)  NOT NULL UNIQUE,
  mot_de_passe  VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS departement (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  nom            VARCHAR(100) NOT NULL UNIQUE,
  date_creation  DATE         NOT NULL,
  specialite     VARCHAR(100) NOT NULL
);
CREATE TABLE IF NOT EXISTS filiere (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  nom             VARCHAR(100) NOT NULL,
  id_departement  INT          NOT NULL,
  UNIQUE KEY uq_filiere_nom_departement (nom, id_departement),
  CONSTRAINT fk_filiere_departement FOREIGN KEY (id_departement)
    REFERENCES departement (id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS module (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  nom          VARCHAR(100) NOT NULL,
  description  TEXT         NOT NULL,
  id_filiere   INT          NOT NULL,
  UNIQUE KEY uq_module_nom_filiere (nom, id_filiere),
  CONSTRAINT fk_module_filiere FOREIGN KEY (id_filiere)
    REFERENCES filiere (id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS element_module (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  nom          VARCHAR(100) NOT NULL,
  description  TEXT         NOT NULL,
  id_module    INT          NOT NULL,
  UNIQUE KEY uq_element_nom_module (nom, id_module),
  CONSTRAINT fk_element_module FOREIGN KEY (id_module)
    REFERENCES module (id) ON DELETE RESTRICT
);
