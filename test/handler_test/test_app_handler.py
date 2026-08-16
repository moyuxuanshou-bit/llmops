from pkg.response import HttpCode
import pytest

class TestAppHandler:
    def test_example(self):
        print('test_example')
        assert 1==1

    def test_completion(self,client):
        resp=client.post('/app/completion',json={'query':'你好请介绍LLM的发展历史'})
        assert resp.status_code == 200
        assert resp.json.get('code') == HttpCode.SUCCESS
        print('response:',resp.json)

    @pytest.mark.parametrize('params',(
            {'query':'你好你是谁?','name':'jack'},
            {'query':None,'name':None},
    ))
    def test_completion2(self,params,client):
        resp=client.post('/app/completion',json={'query':params['query']})
        assert resp.status_code == 200

        if params['query'] is None or len(params['query']) > 2000:
            assert resp.json.get('code') == HttpCode.VALIDATION_ERROR
        else:
            assert resp.json.get('code') == HttpCode.SUCCESS
        print('response:',resp.json)