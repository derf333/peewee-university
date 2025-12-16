import unittest
import os
from university_peewee import UniversityDBPeewee, Student, Course, StudentCourse


class TestUniversityDBPeewee(unittest.TestCase):
    """Тесты для Peewee версии университетской БД"""

    def setUp(self):
        """Настройка перед каждым тестом"""
        self.test_db_name = 'test_university_peewee.db'
        self.uni_db = UniversityDBPeewee(self.test_db_name)
        self.uni_db.connect()
        self.uni_db.create_tables()

    def tearDown(self):
        """Очистка после каждого теста"""
        self.uni_db.close()
        if os.path.exists(self.test_db_name):
            os.remove(self.test_db_name)

    def test_create_tables(self):
        """Тест создания таблиц"""
        self.assertTrue(Student.table_exists())
        self.assertTrue(Course.table_exists())
        self.assertTrue(StudentCourse.table_exists())

    def test_insert_initial_data(self):
        """Тест вставки начальных данных"""
        self.uni_db.insert_initial_data()

        self.assertEqual(Student.select().count(), 4)
        self.assertEqual(Course.select().count(), 2)
        self.assertEqual(StudentCourse.select().count(), 4)

        python_course = Course.get(Course.name == 'python')
        self.assertEqual(python_course.name, 'python')

        max_student = Student.get(Student.name == 'Max')
        self.assertEqual(max_student.surname, 'Brooks')
        self.assertEqual(max_student.age, 24)

    def test_get_students_over_30(self):
        """Тест запроса студентов старше 30"""
        self.uni_db.insert_initial_data()
        students = self.uni_db.get_students_over_30()

        self.assertEqual(len(students), 2)

        ages = {student.age for student in students}
        self.assertIn(45, ages)
        self.assertIn(34, ages)

    def test_get_students_on_python(self):
        """Тест запроса студентов на курсе python"""
        self.uni_db.insert_initial_data()
        students = self.uni_db.get_students_on_python()

        self.assertEqual(len(students), 3)

        names = {f"{student.name} {student.surname}" for student in students}
        self.assertIn('Max Brooks', names)
        self.assertIn('John Stones', names)
        self.assertIn('Andy Wings', names)

    def test_execute_raw_query(self):
        """Тест универсального метода для сырых запросов"""
        self.uni_db.insert_initial_data()

        results = self.uni_db.execute_raw_query(
            "SELECT name FROM students WHERE age > ?",
            (30,)
        )

        self.assertEqual(len(results), 2)
        names = {row[0] for row in results}
        self.assertIn('Andy', names)
        self.assertIn('Kate', names)

    def test_add_student_to_course(self):
        """Тест добавления студента на курс"""
        self.uni_db.insert_initial_data()

        success = self.uni_db.add_student_to_course(4, 1)
        self.assertTrue(success)

        kate_courses = self.uni_db.get_student_courses(4)
        course_names = {course.name for course in kate_courses}

        self.assertIn('java', course_names)
        self.assertIn('python', course_names)

    def test_duplicate_data_prevention(self):
        """Тест предотвращения дублирования данных"""
        self.uni_db.insert_initial_data()
        first_count = Student.select().count()

        self.uni_db.insert_initial_data()
        second_count = Student.select().count()

        self.assertEqual(first_count, second_count)


def run_tests():
    """Запуск тестов"""
    unittest.main(verbosity=2)


if __name__ == "__main__":
    run_tests()