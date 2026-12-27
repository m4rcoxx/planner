DROP DATABASE IF EXISTS planner;
CREATE DATABASE planner TEMPLATE template0 ENCODING 'UTF8'
    LC_COLLATE 'ru_RU.UTF-8' LC_CTYPE 'ru_RU.UTF-8';
\connect planner
SET client_encoding = 'UTF8';

CREATE TABLE users (
    id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  varchar(100) NOT NULL,
    phone varchar(20)  NOT NULL CONSTRAINT unique_phone UNIQUE
);
CREATE TABLE trips (
    id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title     varchar(150) NOT NULL,
    starts_on date NOT NULL,
    ends_on   date NOT NULL,
    CONSTRAINT trip_dates CHECK (ends_on >= starts_on)
);
CREATE TABLE places (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    varchar(100) NOT NULL,
    city    varchar(80)  NOT NULL,
    address varchar(200) NOT NULL,
    CONSTRAINT unique_place UNIQUE (name, city)
);
CREATE TABLE lodgings (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    varchar(100) NOT NULL,
    city    varchar(80)  NOT NULL,
    address varchar(200) NOT NULL,
    CONSTRAINT unique_lodging UNIQUE (name, city)
);
CREATE TABLE eateries (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    varchar(100) NOT NULL,
    cuisine varchar(40)  NOT NULL,
    address varchar(200) NOT NULL,
    CONSTRAINT unique_eatery UNIQUE (name, address)
);
CREATE TABLE trip_members (
    trip_id integer NOT NULL REFERENCES trips ON DELETE RESTRICT,
    user_id integer NOT NULL REFERENCES users ON DELETE RESTRICT,
    role    varchar(20) NOT NULL,
    PRIMARY KEY (trip_id, user_id),
    CONSTRAINT known_role CHECK (role IN ('организатор', 'участник'))
);
CREATE TABLE visits (
    trip_id    integer NOT NULL REFERENCES trips ON DELETE RESTRICT,
    place_id   integer NOT NULL REFERENCES places ON DELETE RESTRICT,
    visited_on date NOT NULL,
    PRIMARY KEY (trip_id, place_id, visited_on)
);
CREATE TABLE stays (
    trip_id    integer NOT NULL REFERENCES trips ON DELETE RESTRICT,
    lodging_id integer NOT NULL REFERENCES lodgings ON DELETE RESTRICT,
    check_in   timestamp NOT NULL,
    check_out  timestamp NOT NULL,
    PRIMARY KEY (trip_id, lodging_id, check_in),
    CONSTRAINT stay_times CHECK (check_out > check_in)
);
CREATE TABLE meals (
    trip_id   integer NOT NULL REFERENCES trips ON DELETE RESTRICT,
    eatery_id integer NOT NULL REFERENCES eateries ON DELETE RESTRICT,
    eaten_on  date NOT NULL,
    meal_type varchar(20) NOT NULL,
    PRIMARY KEY (trip_id, eatery_id, eaten_on, meal_type),
    CONSTRAINT known_meal CHECK (meal_type IN ('завтрак', 'обед', 'ужин'))
);

INSERT INTO users (name, phone) VALUES
 ('Анна Соколова','+7 900 100-10-01'), ('Илья Петров','+7 900 100-10-02'),
 ('Мария Ким','+7 900 100-10-03'), ('Даниил Орлов','+7 900 100-10-04'),
 ('Ольга Смирнова','+7 900 100-10-05');
INSERT INTO trips (title, starts_on, ends_on) VALUES
 ('Выходные в Петербурге','2026-06-12','2026-06-14'),
 ('День в Казани','2026-06-20','2026-06-20');
INSERT INTO places (name, city, address) VALUES
 ('Эрмитаж','Санкт-Петербург','Дворцовая пл., 2'),
 ('Петропавловская крепость','Санкт-Петербург','Петропавловская крепость, 3'),
 ('Русский музей','Санкт-Петербург','Инженерная ул., 4'),
 ('Казанский Кремль','Казань','Кремль');
INSERT INTO lodgings (name, city, address) VALUES
 ('Нева','Санкт-Петербург','Невский пр., 1');
INSERT INTO eateries (name, cuisine, address) VALUES
 ('Пышечная','русская','Большая Конюшенная ул., 25'),
 ('Хинкальная','грузинская','Садовая ул., 10'),
 ('Дом чая','татарская','ул. Баумана, 20');
INSERT INTO trip_members VALUES
 (1,1,'организатор'), (1,2,'участник'), (1,3,'участник'),
 (2,1,'организатор'), (2,4,'участник');
INSERT INTO visits VALUES
 (1,1,'2026-06-12'), (1,2,'2026-06-13'), (1,3,'2026-06-14'), (2,4,'2026-06-20');
INSERT INTO stays VALUES (1,1,'2026-06-12 14:00','2026-06-14 12:00');
INSERT INTO meals VALUES
 (1,1,'2026-06-12','обед'), (1,2,'2026-06-13','ужин'), (2,3,'2026-06-20','обед');
