-- For a fresh MySQL schema, run after creating primary keys and before foreign keys.
-- Included at that point by prepare_member3_mysql.py. Review any existing-schema upgrade with Member 2.
ALTER TABLE rsy_ship MODIFY ship_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each cruise ship.';
ALTER TABLE rsy_port MODIFY port_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each cruise port.';
ALTER TABLE rsy_trip MODIFY trip_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each cruise trip.';
ALTER TABLE rsy_stateroom MODIFY room_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each stateroom.';
ALTER TABLE rsy_restaurant MODIFY restaurant_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each restaurant or bar.';
ALTER TABLE rsy_activity MODIFY activity_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each activity or recreational facility.';
ALTER TABLE rsy_trip_stop MODIFY stop_id INT NOT NULL AUTO_INCREMENT
    COMMENT 'Unique identifier for each trip stop.';
