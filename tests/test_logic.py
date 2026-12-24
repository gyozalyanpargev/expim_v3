import pytest
from app.logic import connect,setup,report,add,reset_spec
@pytest.fixture
def c(tmp_path):
    p=tmp_path/'test.db';setup(p)
    with connect(p) as db:yield db

def test_fifo(c):
    a=report(c)['sales'][0]
    assert a['cogs']==1800 and [x['qty'] for x in a['fifo']]==[1,1]

def test_finances(c):
    r=report(c)
    assert r['totals']=={'revenue':6900,'cogs':4000,'expenses':1290,'profit':1610,'margin':23.33}
    assert {s['product']:s['qty'] for s in r['inventory']}=={'A':1,'B':3}

def test_oversell(c):
    with pytest.raises(ValueError):add(c,'sale',dict(day='2026-12-08',market='WB',product='A',qty=100,price=100,commission=0,logistics=0,ads=0))
    assert len(report(c)['sales'])==3

def test_backdated_fifo(c):
    add(c,'receipt',dict(day='2026-12-02',product='A',qty=1,cost=500))
    assert report(c)['sales'][0]['cogs']==1300

def test_reset_with_marketplace_ids(c):
    c.execute("INSERT INTO marketplace_ids VALUES('Ozon','sku-1','A')")
    reset_spec(c)
    assert report(c)['totals']['profit']==1610
