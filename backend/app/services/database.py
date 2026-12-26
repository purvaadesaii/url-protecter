import os

import mysql.connector
from mysql.connector import Error as MySQLError


class DatabaseError(Exception):
    pass


def connect():
    try:
        return mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", "root"),
            database=os.getenv("MYSQL_DATABASE", "phishing_detector"),
            connection_timeout=4,
        )
    except (MySQLError, ValueError) as error:
        raise DatabaseError(str(error)) from error


def save_detection(result):
    connection = connect()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO detections (url, classification, risk_score) "
            "VALUES (%s, %s, %s)",
            (result["url"], result["label"], result["risk_score"]),
        )
        connection.commit()
        return cursor.lastrowid
    except MySQLError as error:
        connection.rollback()
        raise DatabaseError(str(error)) from error
    finally:
        connection.close()


def get_dashboard_data():
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(classification = 'Phishing') AS phishing, "
            "SUM(classification = 'Suspicious') AS suspicious, "
            "SUM(classification = 'Safe') AS safe "
            "FROM detections"
        )
        summary = cursor.fetchone()
        cursor.execute(
            "SELECT id, url, classification AS label, risk_score, "
            "created_at FROM detections ORDER BY created_at DESC, id DESC LIMIT 10"
        )
        history = cursor.fetchall()
        for row in history:
            row["created_at"] = row["created_at"].isoformat(sep=" ", timespec="seconds")
        return {"summary": summary, "history": history}
    except MySQLError as error:
        raise DatabaseError(str(error)) from error
    finally:
        connection.close()
