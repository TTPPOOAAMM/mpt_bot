from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Specialty, QuizResult

SPECIALTIES_DATA = [
    {
        "code": "09.02.12",
        "title": "Администратор баз данных",
        "cluster": "data_ai",
        "description": "Проектирование и создание баз данных, защита данных от несанкционированного доступа, резервное копирование и оптимизация производительности СУБД.",
        "career_paths": "DBA, инженер баз данных, специалист по сопровождению информационных систем."
    },
    {
        "code": "09.02.12",
        "title": "Аналитик данных",
        "cluster": "data_ai",
        "description": "Сбор и анализ требований, моделирование бизнес-процессов (BPMN, UML), работа с SQL, построение интерактивных дашбордов и выявление инсайтов для бизнеса.",
        "career_paths": "Бизнес-аналитик, системный аналитик, data-аналитик, BI-разработчик."
    },
    {
        "code": "09.02.10",
        "title": "Разработчик компьютерных игр, дополненной и виртуальной реальности",
        "cluster": "gamedev_xr",
        "description": "Полный цикл создания игр и иммерсивных продуктов: 3D-моделирование, разработка графического интерфейса (UI), физика и программирование AR/VR-приложений.",
        "career_paths": "Game Developer, VR/AR разработчик, 3D-моделлер, технический дизайнер."
    },
    {
        "code": "09.02.13",
        "title": "Специалист по работе с искусственным интеллектом",
        "cluster": "data_ai",
        "description": "Обучение готовых моделей искусственного интеллекта, написание кода для ML-алгоритмов, администрирование баз данных и внедрение нейросетевых решений.",
        "career_paths": "AI-инженер, ML-специалист, Data Scientist, разработчик интеллектуальных сервисов."
    },
    {
        "code": "09.02.11",
        "title": "Программист (Разработка и управление ПО)",
        "cluster": "software_dev",
        "description": "Создание веб- и мобильных решений, бизнес-приложений, проектирование информационных систем, работа с алгоритмами и архитектурой аппаратных средств.",
        "career_paths": "Программист, Software Engineer, разработчик мобильных или корпоративных систем."
    },
    {
        "code": "09.02.09",
        "title": "Разработчик WEB-приложений",
        "cluster": "web_multimedia",
        "description": "Создание динамичных сайтов и веб-сервисов, проектирование адаптивных интерфейсов (Frontend), серверной части (Backend, API) и баз данных.",
        "career_paths": "Frontend-разработчик, Backend-разработчик, Full Stack Developer, UI/UX дизайнер."
    },
    {
        "code": "55.02.02",
        "title": "Анимация и анимационное кино (по видам)",
        "cluster": "web_multimedia",
        "description": "Создание 2D- и 3D-анимации, раскадровка, режиссура анимационных сцен, работа с персонажами, монтажом и мультимедийной графикой. Поступление по творческому испытанию (только на базе 9 классов).",
        "career_paths": "Художник-аниматор, 2D/3D-аниматор, моушн-дизайнер, специалист по визуальным эффектам."
    },
    {
        "code": "10.02.05",
        "title": "Техник по защите информации",
        "cluster": "cybersecurity",
        "description": "Защита автоматизированных систем от взломов, утечек и хакерских атак, криптография, анализ уязвимостей сетей и правовое обеспечение безопасности.",
        "career_paths": "Специалист по кибербезопасности, пентестер, аналитик SOC, администратор безопасности сетей."
    },
    {
        "code": "25.02.08",
        "title": "Оператор беспилотных летательных аппаратов",
        "cluster": "hardware_robotics",
        "description": "Пилотирование, техобслуживание и программирование БПЛА, обработка информации с бортовых датчиков, картографирование и мониторинг территорий.",
        "career_paths": "Внешний пилот БПЛА, специалист по аэросъемке, техник по обслуживанию дронов."
    },
    {
        "code": "09.02.08",
        "title": "Техник по интеллектуальным интегрированным системам",
        "cluster": "hardware_robotics",
        "description": "Создание систем интернета вещей (IoT), киберфизических комплексов, умных городов, автоматизация промышленных линий и систем сбора данных с датчиков.",
        "career_paths": "Инженер IoT, разработчик встраиваемых систем, специалист по промышленной автоматизации."
    },
    {
        "code": "09.02.06",
        "title": "Системный администратор",
        "cluster": "sysadmin_hardware",
        "description": "Настройка и обслуживание сетевого оборудования (роутеры, коммутаторы, VLAN), серверов на базе Linux и Windows Server, защита корпоративных сетей.",
        "career_paths": "Системный администратор, сетевой инженер, DevOps-инженер базового уровня."
    },
    {
        "code": "09.02.01",
        "title": "Специалист по компьютерным системам",
        "cluster": "sysadmin_hardware",
        "description": "Сборка, диагностика, ремонт и модернизация микропроцессорной техники, настройка периферийных устройств и базового системного софта.",
        "career_paths": "Сервисный инженер, техник по обслуживанию вычислительной техники, сборщик ПК."
    },
    {
        "code": "40.02.04",
        "title": "Юрист",
        "cluster": "law",
        "description": "Применение норм права, защита интересов граждан и организаций, составление правовой документации, консультирование и ведение переговоров.",
        "career_paths": "Юрисконсульт, специалист юридического отдела, помощник адвоката, судебный пристав."
    },
]

STUDY_INFO_BY_CODE: dict[str, dict[str, str]] = {
    "09.02.01": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.06": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.08": {
        "duration_9": "2 года 10 мес.",
        "duration_11": "1 год 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.09": {
        "duration_9": "2 года 10 мес.",
        "duration_11": "1 год 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.10": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.11": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.12": {
        "duration_9": "2 года 10 мес.",
        "duration_11": "1 год 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "09.02.13": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "10.02.05": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "25.02.08": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "2 года 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "40.02.04": {
        "duration_9": "2 года 10 мес.",
        "duration_11": "1 год 10 мес.",
        "admission": "Средний балл аттестата",
        "deadlines": "20 июня — 15 августа",
    },
    "55.02.02": {
        "duration_9": "3 года 10 мес.",
        "duration_11": "приёма нет",
        "admission": "Вступительное испытание (творческое задание)",
        "deadlines": "20 июня — 10 августа",
    },
}


def format_study_info(code: str) -> str:
    """Возвращает блок со сроками обучения и условиями поступления по коду."""
    info = STUDY_INFO_BY_CODE.get(code)
    if not info:
        return ""
    return (
        f"⏳ <b>Срок обучения:</b> 9 кл. — {info['duration_9']} | 11 кл. — {info['duration_11']}\n"
        f"📝 <b>Поступление:</b> {info['admission']} ({info['deadlines']})"
    )


async def seed_specialties(session: AsyncSession) -> None:
    """Синхронизирует справочник специальностей с SPECIALTIES_DATA."""
    existing = list((await session.execute(select(Specialty))).scalars().all())
    if not existing:
        for item in SPECIALTIES_DATA:
            session.add(Specialty(**item))
        await session.commit()
        return

    desired_keys = {(item["code"], item["title"]): item for item in SPECIALTIES_DATA}
    existing_by_key = {(spec.code, spec.title): spec for spec in existing}

    # Удаляем устаревшие специальности (например, 09.02.07), предварительно очистив ссылки в результатах
    removed_ids = [
        spec.id for key, spec in existing_by_key.items() if key not in desired_keys
    ]
    if removed_ids:
        await session.execute(
            delete(QuizResult).where(QuizResult.recommended_specialty_id.in_(removed_ids))
        )
        await session.execute(
            delete(Specialty).where(Specialty.id.in_(removed_ids))
        )

    # Обновляем существующие и добавляем недостающие
    for key, item in desired_keys.items():
        if key in existing_by_key:
            spec = existing_by_key[key]
            spec.cluster = item["cluster"]
            spec.description = item["description"]
            spec.career_paths = item["career_paths"]
        else:
            session.add(Specialty(**item))

    await session.commit()