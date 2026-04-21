class Config:
    SECRET_KEY = "clave_secreta_super_segura"
    SQLALCHEMY_DATABASE_URI = (
        "mssql+pyodbc://@BRUNOHP\\SQLEXPRESS/LogisticaDB?"
        "driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False