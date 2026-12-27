from django.db import migrations, models
from django.db.models.functions import Lower


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql=(
                        'CREATE UNIQUE INDEX "acct_user_email_uniq" '
                        'ON "auth_user" ("email")'
                    ),
                    reverse_sql='DROP INDEX "acct_user_email_uniq"',
                ),
                migrations.RunSQL(
                    sql=(
                        'CREATE UNIQUE INDEX "acct_user_email_ci_uniq" '
                        'ON "auth_user" (LOWER("email"))'
                    ),
                    reverse_sql='DROP INDEX "acct_user_email_ci_uniq"',
                ),
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="customuser",
                    name="email",
                    field=models.EmailField(max_length=254, unique=True),
                ),
                migrations.AddConstraint(
                    model_name="customuser",
                    constraint=models.UniqueConstraint(
                        Lower("email"),
                        name="acct_user_email_ci_uniq",
                    ),
                ),
            ],
        ),
    ]
