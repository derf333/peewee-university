from peewee import *
import datetime
import os

db = SqliteDatabase('university_peewee.db')


class BaseModel(Model):
    class Meta:
        database = db


class Student(BaseModel):
    """Модель студента"""
    id = AutoField(primary_key=True)
    name = CharField(max_length=50, null=False)
    surname = CharField(max_length=50, null=False)
    age = IntegerField(constraints=[Check('age >= 0 AND age <= 100')])
    city = CharField(max_length=50)

    class Meta:
        table_name = 'students'
        indexes = (
            (('surname', 'name'), False),
        )

    def __str__(self):
        return f"{self.name} {self.surname}, {self.age} лет, г.{self.city}"


class Course(BaseModel):
    """Модель курса"""
    id = AutoField(primary_key=True)
    name = CharField(max_length=100, null=False, unique=True)
    time_start = DateField(null=False)
    time_end = DateField(null=False)

    class Meta:
        table_name = 'courses'
        constraints = [Check('time_end > time_start')]

    def __str__(self):
        return f"{self.name} ({self.time_start} - {self.time_end})"


class StudentCourse(BaseModel):
    """Связующая таблица (многие-ко-многим)"""
    student = ForeignKeyField(Student, backref='courses', on_delete='CASCADE')
    course = ForeignKeyField(Course, backref='students', on_delete='CASCADE')

    class Meta:
        table_name = 'student_courses'
        primary_key = CompositeKey('student', 'course')


class UniversityDBPeewee:
    """Класс для работы с университетской БД через Peewee"""

    def __init__(self, db_name='university_peewee.db'):
        self.db = SqliteDatabase(db_name)
        self.models = [Student, Course, StudentCourse]

        for model in self.models:
            model._meta.database = self.db

    def connect(self):
        """Подключение к базе данных"""
        self.db.connect()

    def close(self):
        """Закрытие соединения"""
        if not self.db.is_closed():
            self.db.close()

    def create_tables(self):
        """Создание таблиц"""
        with self.db:
            self.db.create_tables(self.models, safe=True)
        print("Таблицы созданы")

    def drop_tables(self):
        """Удаление таблиц (для тестов)"""
        with self.db:
            self.db.drop_tables(self.models, safe=True)
        print("Таблицы удалены")

    def is_database_empty(self):
        """Проверка, пустая ли база"""
        return not Student.select().exists() and not Course.select().exists()

    def insert_initial_data(self):
        """Заполнение начальными данными если база пустая"""
        if not self.is_database_empty():
            print("База уже содержит данные, пропускаем заполнение")
            return

        print("Заполняем базу данных...")

        python_course = Course.create(
            id=1,
            name='python',
            time_start=datetime.date(2021, 7, 21),
            time_end=datetime.date(2021, 8, 21)
        )

        java_course = Course.create(
            id=2,
            name='java',
            time_start=datetime.date(2021, 7, 13),
            time_end=datetime.date(2021, 8, 16)
        )

        students_data = [
            {'id': 1, 'name': 'Max', 'surname': 'Brooks', 'age': 24, 'city': 'Spb'},
            {'id': 2, 'name': 'John', 'surname': 'Stones', 'age': 16, 'city': 'Spb'},
            {'id': 3, 'name': 'Andy', 'surname': 'Wings', 'age': 45, 'city': 'Manhester'},
            {'id': 4, 'name': 'Kate', 'surname': 'Brooks', 'age': 34, 'city': 'Spb'}
        ]

        student_objects = []
        for data in students_data:
            student = Student.create(**data)
            student_objects.append(student)

        # Max, John, Andy → python
        # Kate → java
        StudentCourse.create(student=student_objects[0], course=python_course)
        StudentCourse.create(student=student_objects[1], course=python_course)
        StudentCourse.create(student=student_objects[2], course=python_course)
        StudentCourse.create(student=student_objects[3], course=java_course)

        print("Данные добавлены")

    # 1. Все студенты старше 30 лет
    def get_students_over_30(self):
        """Студенты старше 30 лет"""
        query = Student.select().where(Student.age > 30)
        return list(query)

    def get_students_on_python(self):
        """Студенты на курсе python"""
        query = (Student
                 .select()
                 .join(StudentCourse)
                 .join(Course)
                 .where(Course.name == 'python'))
        return list(query)

    def get_students_on_python_from_spb(self):
        """Студенты из Spb на курсе python"""
        query = (Student
                 .select()
                 .join(StudentCourse)
                 .join(Course)
                 .where((Course.name == 'python') & (Student.city == 'Spb')))
        return list(query)

    def execute_raw_query(self, sql_query, params=None):
        """
        Выполнение произвольного SQL-запроса

        Args:
            sql_query (str): SQL запрос
            params (tuple): Параметры для запроса

        Returns:
            list: Результаты запроса
        """
        cursor = self.db.execute_sql(sql_query, params)
        return cursor.fetchall()

    def get_student_by_id(self, student_id):
        """Получить студента по ID"""
        try:
            return Student.get(Student.id == student_id)
        except Student.DoesNotExist:
            return None

    def get_course_by_name(self, course_name):
        """Получить курс по названию"""
        try:
            return Course.get(Course.name == course_name)
        except Course.DoesNotExist:
            return None

    def add_student_to_course(self, student_id, course_id):
        """Добавить студента на курс"""
        try:
            student = Student.get(Student.id == student_id)
            course = Course.get(Course.id == course_id)
            StudentCourse.create(student=student, course=course)
            return True
        except Exception as e:
            print(f"Ошибка: {e}")
            return False

    def get_student_courses(self, student_id):
        """Получить все курсы студента"""
        query = (Course
                 .select()
                 .join(StudentCourse)
                 .join(Student)
                 .where(Student.id == student_id))
        return list(query)

    def get_course_students(self, course_id):
        """Получить всех студентов курса"""
        query = (Student
                 .select()
                 .join(StudentCourse)
                 .join(Course)
                 .where(Course.id == course_id))
        return list(query)


def demo():
    """Демонстрация работы с Peewee"""
    uni_db = UniversityDBPeewee()

    try:
        uni_db.connect()

        uni_db.create_tables()

        uni_db.insert_initial_data()

        print("\n" + "=" * 60)
        print("ДЕМОНСТРАЦИЯ PEEWEE ORM")
        print("=" * 60)

        print("\n1. Студенты старше 30 лет:")
        students_over_30 = uni_db.get_students_over_30()
        for student in students_over_30:
            print(f"  {student}")

        print("\n2. Студенты на курсе 'python':")
        python_students = uni_db.get_students_on_python()
        for student in python_students:
            print(f"  {student}")

        print("\n3. Студенты из Spb на курсе 'python':")
        python_spb_students = uni_db.get_students_on_python_from_spb()
        for student in python_spb_students:
            print(f"  {student}")

        print("\n4. Использование execute_raw_query:")

        raw_query = """
            SELECT s.name, s.surname, c.name as course_name
            FROM students s
            JOIN student_courses sc ON s.id = sc.student_id
            JOIN courses c ON c.id = sc.course_id
            ORDER BY s.surname, c.name
        """
        results = uni_db.execute_raw_query(raw_query)
        print("  Все студенты с их курсами:")
        for row in results:
            print(f"  {row[0]} {row[1]} → {row[2]}")

        print("\n  Студенты из определенного города:")
        city_query = "SELECT name, surname, age FROM students WHERE city = ?"
        results = uni_db.execute_raw_query(city_query, ('Spb',))
        for row in results:
            print(f"  {row[0]} {row[1]}, {row[2]} лет")

        print("\n5. Дополнительные возможности Peewee:")

        student = uni_db.get_student_by_id(1)
        if student:
            print(f"  Студент с ID=1: {student}")

        print("\n  Курсы студента Max Brooks:")
        courses = uni_db.get_student_courses(1)
        for course in courses:
            print(f"  - {course}")

        print("\n  Студенты курса 'python':")
        students = uni_db.get_course_students(1)
        for stud in students:
            print(f"  - {stud}")

        print("\n6. Query Builder Peewee (без сырого SQL):")

        query = (Student
                 .select()
                 .join(StudentCourse)
                 .join(Course)
                 .where((Student.age > 20) &
                        (Course.time_start.month == 7))
                 .order_by(Student.age.desc()))

        print("  Студенты старше 20 на курсах июля:")
        for student in query:
            print(f"  {student.name} {student.surname}, {student.age} лет")

        print("\n" + "=" * 60)
        print("Демонстрация завершена!")

    except Exception as e:
        print(f"Ошибка: {e}")

    finally:
        uni_db.close()


if __name__ == "__main__":
    demo()