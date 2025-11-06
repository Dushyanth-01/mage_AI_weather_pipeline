from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
from mage_ai.io.postgres import Postgres
from pandas import DataFrame
from os import path

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


@data_exporter
def export_data_to_postgres(df: DataFrame, **kwargs) -> None:
    """
    Export transformed data into PostgreSQL database.
    """
    schema_name = 'public'
    table_name = 'weather_data'
    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config_profile = 'default'

    # Clean unwanted internal columns
    for col in ['_state', '_city']:
        if col in df.columns:
            df = df.drop(columns=[col])
    df = df.loc[:, ~df.columns.str.startswith('__')]

    with Postgres.with_config(ConfigFileLoader(config_path, config_profile)) as loader:
        conn = loader.conn
        cursor = conn.cursor()

        # Force-drop the old table before recreating
        cursor.execute(f"DROP TABLE IF EXISTS {schema_name}.{table_name};")
        conn.commit()

        loader.export(
            df,
            schema_name,
            table_name,
            index=False,
            if_exists='replace',  # recreate with current columns
        )