-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Hôte : 127.0.0.1
-- Généré le : mar. 03 nov. 2026 à 15:58
-- Version du serveur : 10.11.16-MariaDB
-- Version de PHP : 8.5.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de données : `traceforum`
--

-- --------------------------------------------------------

--
-- Structure de la table `activite`
--

CREATE TABLE `activite` (
  `IDAct` int(11) NOT NULL,
  `Titre` varchar(120) NOT NULL DEFAULT '',
  `TypeAct` tinyint(4) NOT NULL DEFAULT 0,
  `IDCat` int(11) DEFAULT NULL
) ENGINE=MyISAM DEFAULT CHARSET=latin1 COLLATE=latin1_swedish_ci;

--
-- Déchargement des données de la table `activite`
--

INSERT INTO `activite` (`IDAct`, `Titre`, `TypeAct`, `IDCat`) VALUES
(1, 'Visiter un lien hypertexte', 0, 1),
(2, 'Afficher une structure (cours,forum)', 0, 1),
(3, 'Afficher les titres des message d\'un forum', 1, 1),
(4, 'Afficher le contenu d\'un message', 1, 2),
(5, 'Connexion', 0, 3),
(6, 'Plier et deplier l\'aborescence d\'une structure', 2, 1),
(7, 'Bouger la ScrollBar', 2, 1),
(8, 'Bouger la Scrollbar en bas (afficher la fin d\'un message)', 2, 1),
(9, 'Repondre a un message', 1, 2),
(10, 'Poster un nouveau message', 1, 2),
(11, 'Modifier le thème de forum', 0, 4);

--
-- Index pour les tables déchargées
--

--
-- Index pour la table `activite`
--
ALTER TABLE `activite`
  ADD PRIMARY KEY (`IDAct`);

--
-- AUTO_INCREMENT pour les tables déchargées
--

--
-- AUTO_INCREMENT pour la table `activite`
--
ALTER TABLE `activite`
  MODIFY `IDAct` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=12;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
