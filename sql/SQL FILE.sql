-- =====================================================================
-- PUSTAKMANDU: ONE-FILE DATABASE SETUP (MYSQL 8 / WORKBENCH)
-- =====================================================================
-- HOW TO USE:
-- 1. Start MySQL Server and open this file in MySQL Workbench.
-- 2. Choose the local MySQL connection and run the WHOLE script once.
-- 3. Refresh Schemas; the database is named `pustakmandu`.
-- 4. Set your own .env credentials, then start the Flask application.
--
-- WARNING: FRESH INSTALL ONLY. The script contains DROP TABLE and
-- DROP VIEW statements; running it against your existing database WILL
-- REPLACE EXISTING RECORDS. Back up any existing database first.
--
-- DATA DATE: Nov 17, 2026 snapshot plus later schema/procedure additions.
-- This cannot include records added only to Manoj's live MySQL database.
-- This SQL is supplied for educational demo use; review any personal data.
-- MySQL 8.0 is needed for the utf8mb4_0900_ai_ci collation.
-- =====================================================================

-- STEP 1. Create and select the database (if not already present).
CREATE DATABASE IF NOT EXISTS `pustakmandu`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE `pustakmandu`;

-- STEP 2. Build the main tables and load the included demo records.
-- The MySQL dump below is retained so its table definitions and values
-- stay identical to the previously supplied backup.

-- FINAL DATABASE EXPORT - FOR FRESH RESTORE OR SUBMISSION ONLY.
-- DO NOT RUN ON YOUR EXISTING POPULATED DATABASE: contains DROP TABLE and sample INSERTs.
-- Contains original 2026-11-17 export, payment/audit tables and application procedures.

-- MySQL dump 10.13  Distrib 8.0.40, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: pustakmandu
-- ------------------------------------------------------
-- Server version	8.0.40

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- BOOK (Sandhya): ISBN, title, author, total copies, catalogue date, active status and category.
-- Table structure for table `book`
--

DROP TABLE IF EXISTS `book`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `book` (
  `book_id` int NOT NULL AUTO_INCREMENT,
  `isbn` varchar(32) NOT NULL,
  `title` varchar(200) NOT NULL,
  `author` varchar(160) NOT NULL,
  `total_copies` int NOT NULL DEFAULT '0',
  `catalogued_on` date NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `category` varchar(100) NOT NULL DEFAULT 'Uncategorised',
  PRIMARY KEY (`book_id`),
  UNIQUE KEY `isbn` (`isbn`),
  CONSTRAINT `chk_book_author` CHECK ((char_length(trim(`author`)) > 0)),
  CONSTRAINT `chk_book_copies` CHECK ((`total_copies` >= 0)),
  CONSTRAINT `chk_book_title` CHECK ((char_length(trim(`title`)) > 0))
) ENGINE=InnoDB AUTO_INCREMENT=50 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `book`
--

LOCK TABLES `book` WRITE;
/*!40000 ALTER TABLE `book` DISABLE KEYS */;
INSERT INTO `book` VALUES (1,'9780141439518','Pride and Prejudice','Jane Austen',5,'2026-11-12',1,'Uncategorised'),(2,'9780141439600','Jane Eyre','Charlotte Bronte',4,'2026-11-12',1,'Uncategorised'),(3,'9780141439556','Wuthering Heights','Emily Bronte',3,'2026-11-12',1,'Uncategorised'),(4,'9780141439471','Frankenstein','Mary Shelley',4,'2026-11-12',1,'Uncategorised'),(5,'9780141439563','Great Expectations','Charles Dickens',5,'2026-11-12',1,'Uncategorised'),(6,'9780141439747','Oliver Twist','Charles Dickens',3,'2026-11-12',1,'Uncategorised'),(7,'9780140449266','The Brothers Karamazov','Fyodor Dostoevsky',3,'2026-11-12',1,'Uncategorised'),(8,'9780140449136','Crime and Punishment','Fyodor Dostoevsky',4,'2026-11-12',1,'Uncategorised'),(9,'9780140447934','Anna Karenina','Leo Tolstoy',4,'2026-11-12',1,'Uncategorised'),(10,'9780140444308','War and Peace','Leo Tolstoy',3,'2026-11-12',1,'Uncategorised'),(11,'9780141439846','Dracula','Bram Stoker',4,'2026-11-12',1,'Uncategorised'),(12,'9780141439662','The Picture of Dorian Gray','Oscar Wilde',4,'2026-11-12',1,'Uncategorised'),(13,'9780141439822','The Adventures of Sherlock Holmes','Arthur Conan Doyle',5,'2026-11-12',1,'Uncategorised'),(14,'9780141439587','The Importance of Being Earnest','Oscar Wilde',3,'2026-11-12',1,'Uncategorised'),(15,'9780140449273','The Count of Monte Cristo','Alexandre Dumas',3,'2026-11-12',1,'Uncategorised'),(16,'9780141439495','The Scarlet Letter','Nathaniel Hawthorne',3,'2026-11-12',1,'Uncategorised'),(17,'9780142437247','Moby Dick','Herman Melville',3,'2026-11-12',1,'Uncategorised'),(18,'9780141439792','The Grapes of Wrath','John Steinbeck',4,'2026-11-12',1,'Uncategorised'),(19,'9780140177398','Of Mice and Men','John Steinbeck',5,'2026-11-12',1,'Uncategorised'),(20,'9780141187761','1984','George Orwell',6,'2026-11-12',1,'Uncategorised'),(21,'9780141036137','Animal Farm','George Orwell',5,'2026-11-12',1,'Uncategorised'),(22,'9780061120084','To Kill a Mockingbird','Harper Lee',6,'2026-11-12',1,'Uncategorised'),(23,'9780743273565','The Great Gatsby','F. Scott Fitzgerald',5,'2026-11-12',1,'Uncategorised'),(24,'9780316769488','The Catcher in the Rye','J. D. Salinger',4,'2026-11-12',1,'Uncategorised'),(25,'9780451524935','The Adventures of Tom Sawyer','Mark Twain',4,'2026-11-12',1,'Uncategorised'),(26,'9780143107323','The Adventures of Huckleberry Finn','Mark Twain',4,'2026-11-12',1,'Uncategorised'),(27,'9780547928227','The Hobbit','J. R. R. Tolkien',6,'2026-11-12',1,'Uncategorised'),(28,'9780618640157','The Fellowship of the Ring','J. R. R. Tolkien',5,'2026-11-12',1,'Uncategorised'),(29,'9780439708180','Harry Potter and the Sorcerers Stone','J. K. Rowling',7,'2026-11-12',1,'Uncategorised'),(30,'9780439064873','Harry Potter and the Chamber of Secrets','J. K. Rowling',6,'2026-11-12',1,'Uncategorised'),(31,'9780062315007','The Alchemist','Paulo Coelho',5,'2026-11-12',1,'Uncategorised'),(32,'9781594631931','The Kite Runner','Khaled Hosseini',5,'2026-11-12',1,'Uncategorised'),(33,'9781594489501','A Thousand Splendid Suns','Khaled Hosseini',5,'2026-11-12',1,'Uncategorised'),(34,'9780307277671','The Road','Cormac McCarthy',4,'2026-11-12',1,'Uncategorised'),(35,'9780307387899','The Girl with the Dragon Tattoo','Stieg Larsson',4,'2026-11-12',1,'Uncategorised'),(36,'9780307474278','The Da Vinci Code','Dan Brown',5,'2026-11-12',1,'Uncategorised'),(37,'9780553380169','A Brief History of Time','Stephen Hawking',4,'2026-11-12',1,'Uncategorised'),(38,'9780393356182','Sapiens','Yuval Noah Harari',5,'2026-11-12',1,'Uncategorised'),(39,'9780062457714','The Subtle Art of Not Giving a Fck','Mark Manson',4,'2026-11-12',1,'Uncategorised'),(40,'9780735211292','Atomic Habits','James Clear',6,'2026-11-12',1,'Uncategorised'),(41,'9780000001000','Learning Python','David Carter',1,'2026-11-17',1,'Technology'),(42,'9780000001002','Database Fundamentals','Sarah Wilson',4,'2026-11-17',1,'Education'),(43,'9780000001003','Introduction to AI','James Miller',3,'2026-11-17',1,'Technology'),(44,'9780000001004','The Hidden Forest','Emma Brown',6,'2026-11-17',1,'Fiction'),(45,'9780000001005','World History Basics','Robert Green',4,'2026-11-17',0,'History');
/*!40000 ALTER TABLE `book` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Temporary view structure for view `book_availability`
--

DROP TABLE IF EXISTS `book_availability`;
/*!50001 DROP VIEW IF EXISTS `book_availability`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `book_availability` AS SELECT 
 1 AS `book_id`,
 1 AS `isbn`,
 1 AS `title`,
 1 AS `author`,
 1 AS `total_copies`,
 1 AS `catalogued_on`,
 1 AS `is_active`,
 1 AS `category`,
 1 AS `available_copies`*/;
SET character_set_client = @saved_cs_client;

--
-- Temporary view structure for view `event_availability`
--

DROP TABLE IF EXISTS `event_availability`;
/*!50001 DROP VIEW IF EXISTS `event_availability`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `event_availability` AS SELECT 
 1 AS `event_id`,
 1 AS `staff_id`,
 1 AS `book_id`,
 1 AS `event_title`,
 1 AS `event_date`,
 1 AS `capacity`,
 1 AS `is_active`,
 1 AS `booked_places`,
 1 AS `remaining_places`*/;
SET character_set_client = @saved_cs_client;

--
-- EVENTM (Sudharshan): organiser, optional book, date, capacity and status.
-- Table structure for table `eventm`
--

DROP TABLE IF EXISTS `eventm`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `eventm` (
  `event_id` int NOT NULL AUTO_INCREMENT,
  `staff_id` int NOT NULL,
  `book_id` int DEFAULT NULL,
  `event_title` varchar(200) NOT NULL,
  `event_date` date NOT NULL,
  `capacity` int NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  PRIMARY KEY (`event_id`),
  KEY `fk_event_staff` (`staff_id`),
  KEY `fk_event_book` (`book_id`),
  CONSTRAINT `fk_event_book` FOREIGN KEY (`book_id`) REFERENCES `book` (`book_id`),
  CONSTRAINT `fk_event_staff` FOREIGN KEY (`staff_id`) REFERENCES `staff` (`staff_id`),
  CONSTRAINT `chk_event_capacity` CHECK ((`capacity` > 0)),
  CONSTRAINT `chk_event_title` CHECK ((char_length(trim(`event_title`)) > 0))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `eventm`
--

LOCK TABLES `eventm` WRITE;
/*!40000 ALTER TABLE `eventm` DISABLE KEYS */;
INSERT INTO `eventm` VALUES (1,6,41,'Python Workshop','2026-12-01',25,1),(2,6,44,'Book Reading Club','2026-12-08',30,1),(3,6,NULL,'Library Community Day','2026-12-15',50,1),(4,6,1,'meet the author','2026-11-18',40,1);
/*!40000 ALTER TABLE `eventm` ENABLE KEYS */;
UNLOCK TABLES;

--
-- EVENTR (Sudharshan): member or visitor registrations for events.
-- Table structure for table `eventr`
--

DROP TABLE IF EXISTS `eventr`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `eventr` (
  `registration_id` int NOT NULL AUTO_INCREMENT,
  `event_id` int NOT NULL,
  `member_id` int DEFAULT NULL,
  `visitor_name` varchar(160) DEFAULT NULL,
  `visitor_email` varchar(254) DEFAULT NULL,
  `registration_date` date NOT NULL DEFAULT (curdate()),
  `is_cancelled` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`registration_id`),
  KEY `fk_registration_member` (`member_id`),
  KEY `idx_registration_event_cancel` (`event_id`,`is_cancelled`),
  CONSTRAINT `fk_registration_event` FOREIGN KEY (`event_id`) REFERENCES `eventm` (`event_id`),
  CONSTRAINT `fk_registration_member` FOREIGN KEY (`member_id`) REFERENCES `member` (`member_id`),
  CONSTRAINT `chk_registration_person` CHECK ((((`member_id` is not null) and (`visitor_name` is null) and (`visitor_email` is null)) or ((`member_id` is null) and (`visitor_name` is not null) and (`visitor_email` is not null) and (char_length(trim(`visitor_name`)) > 0) and (char_length(trim(`visitor_email`)) > 0))))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `eventr`
--

LOCK TABLES `eventr` WRITE;
/*!40000 ALTER TABLE `eventr` DISABLE KEYS */;
INSERT INTO `eventr` VALUES (1,1,2,NULL,NULL,'2026-11-17',0),(2,1,3,NULL,NULL,'2026-11-17',0),(3,2,4,NULL,NULL,'2026-11-17',0),(4,3,NULL,'Anita Shrestha','pm-demo-anita@example.com','2026-11-17',0);
/*!40000 ALTER TABLE `eventr` ENABLE KEYS */;
UNLOCK TABLES;

--
-- FINE / LOAN (Arati): borrowing, returning, overdue charges and payment state.
-- Table structure for table `fine`
--

DROP TABLE IF EXISTS `fine`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `fine` (
  `fine_id` int NOT NULL AUTO_INCREMENT,
  `member_id` int NOT NULL,
  `book_id` int NOT NULL,
  `borrow_date` date NOT NULL,
  `return_date` date DEFAULT NULL,
  `fine_status` varchar(12) NOT NULL DEFAULT 'No fine',
  `is_returned` tinyint(1) NOT NULL DEFAULT '0',
  `fine_amount` decimal(10,2) NOT NULL DEFAULT '0.00',
  PRIMARY KEY (`fine_id`),
  KEY `fk_fine_member` (`member_id`),
  KEY `idx_fine_book_return` (`book_id`,`is_returned`),
  CONSTRAINT `fk_fine_book` FOREIGN KEY (`book_id`) REFERENCES `book` (`book_id`),
  CONSTRAINT `fk_fine_member` FOREIGN KEY (`member_id`) REFERENCES `member` (`member_id`),
  CONSTRAINT `chk_fine_return` CHECK ((((`is_returned` = true) and (`return_date` is not null) and (`return_date` >= `borrow_date`)) or ((`is_returned` = false) and (`return_date` is null)))),
  CONSTRAINT `chk_fine_status` CHECK ((`fine_status` in (_utf8mb4'No fine',_utf8mb4'Unpaid',_utf8mb4'Paid')))
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `fine`
--

LOCK TABLES `fine` WRITE;
/*!40000 ALTER TABLE `fine` DISABLE KEYS */;
INSERT INTO `fine` VALUES (1,2,41,'2026-11-13','2026-11-17','No fine',1,0.00),(2,3,42,'2026-10-23','2026-11-14','Paid',1,40.00),(3,4,43,'2026-11-07','2026-11-15','No fine',1,0.00),(4,5,44,'2026-10-28','2026-11-13','Paid',1,10.00),(5,6,45,'2026-11-15','2026-11-17','No fine',1,0.00),(6,1,40,'2026-11-17','2026-11-17','No fine',1,0.00),(7,4,45,'2026-11-17','2026-11-17','No fine',1,0.00),(8,5,32,'2026-11-17',NULL,'No fine',0,0.00),(9,5,12,'2026-11-17',NULL,'No fine',0,0.00),(10,5,5,'2026-11-17',NULL,'No fine',0,0.00);
/*!40000 ALTER TABLE `fine` ENABLE KEYS */;
UNLOCK TABLES;

--
-- MEMBER (Bibek): reader identity, membership dates and active status.
-- Table structure for table `member`
--

DROP TABLE IF EXISTS `member`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `member` (
  `member_id` int NOT NULL AUTO_INCREMENT,
  `full_name` varchar(160) NOT NULL,
  `email` varchar(254) NOT NULL,
  `join_date` date NOT NULL,
  `expiry_date` date NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `registered_by_staff_id` int NOT NULL,
  PRIMARY KEY (`member_id`),
  UNIQUE KEY `email` (`email`),
  KEY `fk_member_staff` (`registered_by_staff_id`),
  CONSTRAINT `fk_member_staff` FOREIGN KEY (`registered_by_staff_id`) REFERENCES `staff` (`staff_id`),
  CONSTRAINT `chk_member_dates` CHECK ((`expiry_date` >= `join_date`)),
  CONSTRAINT `chk_member_name` CHECK ((char_length(trim(`full_name`)) > 0))
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `member`
--

LOCK TABLES `member` WRITE;
/*!40000 ALTER TABLE `member` DISABLE KEYS */;
INSERT INTO `member` VALUES (1,'Manoj Shahi','shahimanoj025@gmail.com','2026-11-17','2027-11-17',1,4),(2,'Aakash Sharma','pm-demo-aakash@example.com','2026-11-17','2027-11-17',1,4),(3,'Priya Thapa','pm-demo-priya@example.com','2026-11-17','2027-11-17',1,4),(4,'Rohan Karki','pm-demo-rohan@example.com','2026-11-17','2027-11-17',1,4),(5,'Sita Rai','pm-demo-sita@example.com','2026-11-17','2027-11-17',0,4),(6,'Nabin Gurung','pm-demo-nabin@example.com','2026-11-17','2027-11-17',0,4);
/*!40000 ALTER TABLE `member` ENABLE KEYS */;
UNLOCK TABLES;

--
-- MEMBERAUTH: hashed member passwords, stored separately from profiles.
-- Table structure for table `memberauth`
--

DROP TABLE IF EXISTS `memberauth`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `memberauth` (
  `member_id` int NOT NULL,
  `password_hash` varchar(512) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`member_id`),
  CONSTRAINT `fk_memberauth_member` FOREIGN KEY (`member_id`) REFERENCES `member` (`member_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `memberauth`
--

LOCK TABLES `memberauth` WRITE;
/*!40000 ALTER TABLE `memberauth` DISABLE KEYS */;
INSERT INTO `memberauth` VALUES (2,'pbkdf2:sha256:600000$ce56c26d8ae8c41b$7a5ac17dd3d7c212748504f5ffadd335f8c20aeb9e34eb1ec37588aa6a91d4c5','2026-11-17 10:56:33'),(3,'pbkdf2:sha256:600000$ce56c26d8ae8c41b$7a5ac17dd3d7c212748504f5ffadd335f8c20aeb9e34eb1ec37588aa6a91d4c5','2026-11-17 10:56:33'),(4,'pbkdf2:sha256:600000$ce56c26d8ae8c41b$7a5ac17dd3d7c212748504f5ffadd335f8c20aeb9e34eb1ec37588aa6a91d4c5','2026-11-17 10:56:33'),(5,'pbkdf2:sha256:600000$ce56c26d8ae8c41b$7a5ac17dd3d7c212748504f5ffadd335f8c20aeb9e34eb1ec37588aa6a91d4c5','2026-11-17 10:56:33'),(6,'pbkdf2:sha256:600000$ce56c26d8ae8c41b$7a5ac17dd3d7c212748504f5ffadd335f8c20aeb9e34eb1ec37588aa6a91d4c5','2026-11-17 10:56:33');
/*!40000 ALTER TABLE `memberauth` ENABLE KEYS */;
UNLOCK TABLES;

--
-- STAFF (Manoj): seven columns including unique email and password hash.
-- Staff accounts are deactivated via is_active instead of deleting the row.
-- Table structure for table `staff`
--

DROP TABLE IF EXISTS `staff`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `staff` (
  `staff_id` int NOT NULL AUTO_INCREMENT,
  `full_name` varchar(160) NOT NULL,
  `email` varchar(254) NOT NULL,
  `staff_role` varchar(80) NOT NULL,
  `hire_date` date NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `password_hash` varchar(512) NOT NULL,
  PRIMARY KEY (`staff_id`),
  UNIQUE KEY `email` (`email`),
  CONSTRAINT `chk_staff_name` CHECK ((char_length(trim(`full_name`)) > 0)),
  CONSTRAINT `chk_staff_role` CHECK ((`staff_role` in (_utf8mb4'Library Administrator',_utf8mb4'Book Administrator',_utf8mb4'Member Administrator',_utf8mb4'Fine Administrator',_utf8mb4'Event Administrator',_utf8mb4'Librarian',_utf8mb4'Library Assistant',_utf8mb4'Circulation Officer',_utf8mb4'Cataloguing Officer',_utf8mb4'Event Coordinator')))
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `staff`
--

LOCK TABLES `staff` WRITE;
/*!40000 ALTER TABLE `staff` DISABLE KEYS */;
INSERT INTO `staff` VALUES (1,'Manoj Shahi','shahi@library.com','Library Administrator','2026-11-12',1,'pbkdf2:sha256:600000$ZPei2f71x4pFJGhK$c2de59edf4337e0050604562ca7b49563ae83b07b9a4275963b9461f915e0239'),(3,'Sandhya','sandhya@library.com','Book Administrator','2026-11-13',1,'pbkdf2:sha256:600000$pT2MrloLBNT2BAfM$3baea59d769d35ec7c3749f27ae7554ee36b74f7fbf8bebdf127d6c180cd8cda'),(4,'Bibek','bibek@library.com','Member Administrator','2026-11-13',1,'pbkdf2:sha256:600000$9wSXP5HRcnZMRRMr$053950c8b7e03a29e60743009fd03269198cbbbb458cd42baad369b661c16a60'),(5,'Aarati','arati@library.com','Fine Administrator','2026-11-13',1,'pbkdf2:sha256:600000$mAOIMWWzqkVc3hXx$d1c9dfab4625de523ed82103504c699e6c92a1f0674a0da015311743699a1c51'),(6,'Sudharshan','sudharshan@library.com','Event Administrator','2026-11-13',1,'pbkdf2:sha256:600000$9pA8WCB6ctJFyDB7$566470f7d8d1488c759f6555728ced3c9938112a1850110f692c1d0a0231ab59');
/*!40000 ALTER TABLE `staff` ENABLE KEYS */;
UNLOCK TABLES;

--
-- BOOK AVAILABILITY VIEW: remaining copies = total copies - unreturned loans.
-- Final view structure for view `book_availability`
--

/*!50001 DROP VIEW IF EXISTS `book_availability`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `book_availability` AS select `b`.`book_id` AS `book_id`,`b`.`isbn` AS `isbn`,`b`.`title` AS `title`,`b`.`author` AS `author`,`b`.`total_copies` AS `total_copies`,`b`.`catalogued_on` AS `catalogued_on`,`b`.`is_active` AS `is_active`,`b`.`category` AS `category`,(`b`.`total_copies` - (select count(0) from `fine` `f` where ((`f`.`book_id` = `b`.`book_id`) and (`f`.`is_returned` = false)))) AS `available_copies` from `book` `b` */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;

--
-- EVENT AVAILABILITY VIEW: remaining spaces = capacity - active registrations.
-- Final view structure for view `event_availability`
--

/*!50001 DROP VIEW IF EXISTS `event_availability`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `event_availability` AS select `e`.`event_id` AS `event_id`,`e`.`staff_id` AS `staff_id`,`e`.`book_id` AS `book_id`,`e`.`event_title` AS `event_title`,`e`.`event_date` AS `event_date`,`e`.`capacity` AS `capacity`,`e`.`is_active` AS `is_active`,(select count(0) from `eventr` `r` where ((`r`.`event_id` = `e`.`event_id`) and (`r`.`is_cancelled` = false))) AS `booked_places`,(`e`.`capacity` - (select count(0) from `eventr` `r` where ((`r`.`event_id` = `e`.`event_id`) and (`r`.`is_cancelled` = false)))) AS `remaining_places` from `eventm` `e` */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-17 18:03:03


-- =============================================================
-- PustakMandu additions for payment receipts and fine edit audit.
-- The existing sample records and password hashes above are preserved.
-- Historical Paid records intentionally have no fabricated receipt details.
-- =============================================================

-- Optional, non-destructive extension that preserves the original seven/eight-column entity schemas.
-- One payment per loan, associated with the staff member and timestamp.
-- Payment receipts: who recorded a fine payment, how much, and when.
CREATE TABLE IF NOT EXISTS `FinePaymentHistory` (
 payment_id INT AUTO_INCREMENT PRIMARY KEY,
 fine_id INT NOT NULL,
 amount_paid DECIMAL(10,2) NOT NULL,
 recorded_by_staff_id INT NOT NULL,
 paid_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT uq_payment_fine UNIQUE(fine_id),
 CONSTRAINT fk_payment_fine FOREIGN KEY(fine_id) REFERENCES `Fine`(fine_id),
 CONSTRAINT fk_payment_staff FOREIGN KEY(recorded_by_staff_id) REFERENCES `Staff`(staff_id),
 CONSTRAINT chk_payment_positive CHECK (amount_paid > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Audit trail: preserve before/after JSON snapshots when fines are edited.
CREATE TABLE IF NOT EXISTS `FineEditAudit` (
 audit_id INT AUTO_INCREMENT PRIMARY KEY,
 fine_id INT NOT NULL,
 edited_by_staff_id INT NOT NULL,
 edited_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 previous_values JSON NOT NULL,
 new_values JSON NOT NULL,
 CONSTRAINT fk_fine_edit_fine FOREIGN KEY(fine_id) REFERENCES `Fine`(fine_id),
 CONSTRAINT fk_fine_edit_staff FOREIGN KEY(edited_by_staff_id) REFERENCES `Staff`(staff_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- Stored procedures required by Flask project (not present in original dump)
-- MySQL 8.0 stored procedures. No PostgreSQL syntax.
-- These are deployed by scripts/init_db.py; can also run in MySQL Workbench.
DROP PROCEDURE IF EXISTS sp_deactivate_staff;
DROP PROCEDURE IF EXISTS sp_deactivate_book;
DROP PROCEDURE IF EXISTS sp_deactivate_member;
DROP PROCEDURE IF EXISTS sp_issue_loan;
DROP PROCEDURE IF EXISTS sp_return_loan;
DROP PROCEDURE IF EXISTS sp_pay_fine;
DROP PROCEDURE IF EXISTS sp_cancel_event;
DROP PROCEDURE IF EXISTS sp_register_event;
DROP PROCEDURE IF EXISTS sp_cancel_registration;

DELIMITER //
-- Manoj: set a staff account inactive while keeping its history.
CREATE PROCEDURE sp_deactivate_staff(IN p_id INT)
BEGIN
 UPDATE `Staff` SET is_active=FALSE WHERE staff_id=p_id;
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Staff record not found or already inactive'; END IF;
END//

-- Sandhya: archive a book without permanently removing its row.
CREATE PROCEDURE sp_deactivate_book(IN p_id INT)
BEGIN
 UPDATE `Book` SET is_active=FALSE WHERE book_id=p_id;
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Book record not found or already inactive'; END IF;
END//

-- Bibek: deactivate a member without breaking linked borrowing history.
CREATE PROCEDURE sp_deactivate_member(IN p_id INT)
BEGIN
 UPDATE `Member` SET is_active=FALSE WHERE member_id=p_id;
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Member record not found or already inactive'; END IF;
END//

-- Arati: check book/member eligibility and available copies before issue.
CREATE PROCEDURE sp_issue_loan(IN p_member_id INT,IN p_book_id INT,OUT p_new_id INT)
BEGIN
 DECLARE v_active BOOLEAN DEFAULT NULL;
 DECLARE v_total INT DEFAULT NULL;
 DECLARE v_start DATE DEFAULT NULL;
 DECLARE v_expiry DATE DEFAULT NULL;
 DECLARE v_member_active BOOLEAN DEFAULT NULL;
 DECLARE v_out INT DEFAULT 0;
 -- Lock Book row first: competing issues for one title are serialized.
 SELECT is_active,total_copies INTO v_active,v_total FROM `Book` WHERE book_id=p_book_id FOR UPDATE;
 IF v_active IS NULL OR v_active=FALSE THEN
   SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Book unavailable';
 END IF;
 SELECT is_active,join_date,expiry_date INTO v_member_active,v_start,v_expiry
   FROM `Member` WHERE member_id=p_member_id FOR UPDATE;
 IF v_member_active IS NULL OR v_member_active=FALSE OR v_start>CURRENT_DATE OR v_expiry<CURRENT_DATE THEN
   SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Member inactive or membership invalid';
 END IF;
 SELECT COUNT(*) INTO v_out FROM `Fine` WHERE book_id=p_book_id AND is_returned=FALSE;
 IF v_out >= v_total THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='No available copies'; END IF;
 INSERT INTO `Fine`(member_id,book_id,borrow_date,fine_status,is_returned,fine_amount)
 VALUES(p_member_id,p_book_id,CURRENT_DATE,'No fine',FALSE,0.00);
 SET p_new_id=LAST_INSERT_ID();
END//

-- Arati: mark returned, calculate the overdue days and fine amount.
CREATE PROCEDURE sp_return_loan(IN p_id INT)
BEGIN
 DECLARE v_borrow DATE DEFAULT NULL;
 DECLARE v_is_returned BOOLEAN DEFAULT NULL;
 DECLARE v_late INT DEFAULT 0;
 SELECT borrow_date,is_returned INTO v_borrow,v_is_returned FROM `Fine` WHERE fine_id=p_id FOR UPDATE;
 IF v_borrow IS NULL THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Borrowing record not found'; END IF;
 IF v_is_returned=TRUE THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Book already returned'; END IF;
 SET v_late=GREATEST(0,DATEDIFF(CURRENT_DATE,DATE_ADD(v_borrow,INTERVAL 14 DAY)));
 UPDATE `Fine` SET is_returned=TRUE,return_date=CURRENT_DATE,
 fine_status=IF(v_late>0,'Unpaid','No fine'),
 fine_amount=v_late*5.00 WHERE fine_id=p_id;
END//

-- Arati: mark an eligible unpaid, returned loan as paid.
CREATE PROCEDURE sp_pay_fine(IN p_id INT)
BEGIN
 UPDATE `Fine` SET fine_status='Paid' WHERE fine_id=p_id AND is_returned=TRUE AND fine_status='Unpaid';
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='No unpaid returned fine found'; END IF;
END//

-- Sudharshan: cancel an event without deleting its information.
CREATE PROCEDURE sp_cancel_event(IN p_id INT)
BEGIN
 UPDATE `EventM` SET is_active=FALSE WHERE event_id=p_id;
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Event not found or already cancelled'; END IF;
END//

-- Sudharshan: validate event capacity and prevent duplicate bookings.
CREATE PROCEDURE sp_register_event(IN p_event_id INT,IN p_member_id INT,
  IN p_visitor_name VARCHAR(160),IN p_visitor_email VARCHAR(254),OUT p_new_id INT)
BEGIN
 DECLARE v_capacity INT DEFAULT NULL;
 DECLARE v_day DATE DEFAULT NULL;
 DECLARE v_active BOOLEAN DEFAULT NULL;
 DECLARE v_count INT DEFAULT 0;
 DECLARE v_member_email VARCHAR(254) DEFAULT NULL;
 DECLARE v_duplicate INT DEFAULT 0;
 -- Lock event: prevents concurrent requests exceeding capacity.
 SELECT capacity,event_date,is_active INTO v_capacity,v_day,v_active
 FROM `EventM` WHERE event_id=p_event_id FOR UPDATE;
 IF v_capacity IS NULL OR v_active=FALSE OR v_day<CURRENT_DATE THEN
   SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Event unavailable for registration';
 END IF;
 SELECT COUNT(*) INTO v_count FROM `EventR` WHERE event_id=p_event_id AND is_cancelled=FALSE;
 IF v_count>=v_capacity THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Event is full'; END IF;
 IF p_member_id IS NOT NULL THEN
   SELECT email INTO v_member_email FROM `Member` WHERE member_id=p_member_id AND is_active=TRUE;
   IF v_member_email IS NULL OR LOWER(v_member_email)<>LOWER(COALESCE(TRIM(p_visitor_email),'')) THEN
     SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Member ID/email mismatch or inactive member';
   END IF;
   SELECT COUNT(*) INTO v_duplicate FROM `EventR` WHERE event_id=p_event_id AND member_id=p_member_id AND is_cancelled=FALSE;
   IF v_duplicate>0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Member already registered'; END IF;
   INSERT INTO `EventR`(event_id,member_id,registration_date,is_cancelled) VALUES(p_event_id,p_member_id,CURRENT_DATE,FALSE);
 ELSE
   IF LENGTH(TRIM(COALESCE(p_visitor_name,'')))=0 OR LENGTH(TRIM(COALESCE(p_visitor_email,'')))=0 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Visitor name and email required';
   END IF;
   SELECT COUNT(*) INTO v_duplicate FROM `EventR`
      WHERE event_id=p_event_id AND member_id IS NULL AND LOWER(visitor_email)=LOWER(TRIM(p_visitor_email)) AND is_cancelled=FALSE;
   IF v_duplicate>0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Visitor already registered'; END IF;
   INSERT INTO `EventR`(event_id,visitor_name,visitor_email,registration_date,is_cancelled)
     VALUES(p_event_id,TRIM(p_visitor_name),LOWER(TRIM(p_visitor_email)),CURRENT_DATE,FALSE);
 END IF;
 SET p_new_id=LAST_INSERT_ID();
END//

-- Sudharshan: cancel an active registration without deleting its record.
CREATE PROCEDURE sp_cancel_registration(IN p_id INT)
BEGIN
 UPDATE `EventR` SET is_cancelled=TRUE WHERE registration_id=p_id AND is_cancelled=FALSE;
 IF ROW_COUNT()=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Active registration not found'; END IF;
END//
DELIMITER ;

