from django.db import migrations

SERVICES = [
    ("haircut", "Мужская стрижка", "Консультация, мытьё головы, стрижка и укладка.", 1900, 60),
    ("fade", "Фейд", "Плавный переход от коротких висков к объёму сверху.", 2100, 60),
    ("beard", "Моделирование бороды", "Форма, ровный контур и уход за бородой.", 1200, 30),
    ("combo", "Стрижка и борода", "Стрижка, укладка и моделирование бороды.", 2800, 90),
    ("shave", "Бритьё полотенцем", "Горячее полотенце, классическое бритьё и уход.", 1500, 45),
    ("clipper", "Стрижка машинкой", "Ровная длина машинкой и чистая окантовка.", 1000, 30),
]
BARBERS = [
    ("anton", "Антон Власов", "Классические стрижки и фейды"),
    ("darya", "Дарья Орлова", "Текстурные стрижки и укладки"),
    ("mikhail", "Михаил Котов", "Стрижки, борода и бритьё"),
]


def create_demo_catalog(apps, schema_editor):
    Service = apps.get_model("studio", "Service")
    Barber = apps.get_model("studio", "Barber")
    services = Service.objects.using(schema_editor.connection.alias)
    barbers = Barber.objects.using(schema_editor.connection.alias)
    for position, (slug, name, description, price, duration) in enumerate(SERVICES):
        services.get_or_create(slug=slug, defaults={
            "name": name, "description": description, "price": price,
            "duration": duration, "position": position,
        })
    for portrait, (slug, name, specialty) in enumerate(BARBERS, start=1):
        barbers.get_or_create(slug=slug, defaults={
            "name": name, "specialty": specialty, "portrait": portrait,
        })


class Migration(migrations.Migration):
    dependencies = [("studio", "0001_initial")]
    operations = [migrations.RunPython(create_demo_catalog, migrations.RunPython.noop)]
