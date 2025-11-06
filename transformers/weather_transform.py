from datetime import datetime
from typing import Optional
import pandas as pd
from pydantic import BaseModel, Field, validator

if 'transformer' not in globals():
    from mage_ai.data_preparation.decorators import transformer
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


# --- STEP 1: Define a Pydantic model for validation ---
class WeatherRecord(BaseModel):
    date: datetime
    temp_max: float = Field(..., gt=-50, lt=60)
    temp_min: float = Field(..., gt=-50, lt=60)
    precipitation: float = Field(default=0, ge=0)
    wind_max: float = Field(default=0, ge=0)
    city: str
    state: str
    latitude: float
    longitude: float

    @validator('temp_min')
    def validate_temp(cls, v, values):
        """Ensure min temp is not greater than max temp."""
        if 'temp_max' in values and v > values['temp_max']:
            raise ValueError("temp_min cannot be greater than temp_max")
        return v


@transformer
def transform(data: pd.DataFrame, *args, **kwargs) -> pd.DataFrame:
    """
    Weather data transformation block using Pydantic for validation.

    Steps:
    1. Validate and clean raw data using WeatherRecord model.
    2. Create new features (avg_temp, temp_range, region, month, etc.)
    3. Return cleaned daily-level data (excluding raw 'date' column).
    """

    # --- STEP 2: Validate and clean data ---
    valid_records = []
    for record in data.to_dict(orient='records'):
        try:
            validated = WeatherRecord(**record)
            valid_records.append(validated.dict())
        except Exception as e:
            print(f"Skipping invalid record for city {record.get('city')}: {e}")

    if not valid_records:
        raise ValueError("No valid records found after Pydantic validation.")

    df = pd.DataFrame(valid_records)

    # --- STEP 3: Feature engineering ---
    df['avg_temp'] = (df['temp_max'] + df['temp_min']) / 2
    df['temp_range'] = df['temp_max'] - df['temp_min']

    coastal_states = [
        'Tamil Nadu', 'Kerala', 'Andhra Pradesh', 'Goa', 'Maharashtra',
        'Gujarat', 'Odisha', 'West Bengal'
    ]
    df['region'] = df['state'].apply(lambda s: 'Coastal' if s in coastal_states else 'Inland')

    df['month'] = df['date'].dt.month
    df['month_name'] = df['date'].dt.strftime('%B')

    # --- STEP 4: Drop the date column ---
    df.drop(columns=['date'], inplace=True)

    # --- STEP 5: Return final cleaned data ---
    return df[['city', 'state', 'region', 'latitude', 'longitude',
               'temp_max', 'temp_min', 'avg_temp', 'temp_range',
               'precipitation', 'wind_max', 'month', 'month_name']]


@test
def test_output(output, *args) -> None:
    """
    Ensure the transformed output meets schema and quality expectations.
    """
    assert output is not None, "Output is None"
    required_cols = {
        'city', 'state', 'region', 'temp_max', 'temp_min',
        'avg_temp', 'temp_range', 'precipitation', 'wind_max'
    }
    assert required_cols.issubset(set(output.columns)), \
        f"Missing columns: {required_cols - set(output.columns)}"
    assert 'date' not in output.columns, "Date column should not be present"
    assert len(output) > 0, "Output DataFrame is empty"