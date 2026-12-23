from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Literal
from .logic import connect, setup, report, add, reset_spec
import sqlite3
from datetime import date

app = FastAPI(title='EXPIM Analytics')
setup()


class Receipt(BaseModel):
    day: date
    product: str
    qty: int = Field(gt=0)
    cost: int = Field(ge=0)


class Sale(BaseModel):
    day: date
    market: Literal['Ozon', 'WB']
    product: str
    qty: int = Field(gt=0)
    price: int = Field(ge=0)
    commission: int = Field(ge=0, default=0)
    logistics: int = Field(ge=0, default=0)
    ads: int = Field(ge=0, default=0)


@app.get('/')
def home():
    return FileResponse(Path(__file__).with_name('index.html'))


@app.get('/api/report')
def get_report(start: str = '', end: str = '9999'):
    if start > end:
        raise HTTPException(400, 'Некорректный период')
    with connect() as c:
        return report(c, start, end)


@app.post('/api/receipts', status_code=201)
def receipt(v: Receipt):
    try:
        with connect() as c:
            return {'id': add(c, 'receipt', v.model_dump(mode='json'))}
    except (ValueError, sqlite3.IntegrityError) as exc:
        raise HTTPException(400, str(exc))


@app.post('/api/sales', status_code=201)
def sale(v: Sale):
    try:
        with connect() as c:
            return {'id': add(c, 'sale', v.model_dump(mode='json'))}
    except (ValueError, sqlite3.IntegrityError) as exc:
        raise HTTPException(400, str(exc))


@app.post('/api/reset')
def reset():
    with connect() as c:
        reset_spec(c)
        return report(c)
