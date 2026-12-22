import time

from xload import Control
import system.core.my_utils as my
class myClass(Control) :

    def _auto(self) :
        self.DB = self.db('stocks')
        self.skey = self.DB.store("slack_key")
        self.title= '주식주문 검증 보고'
        self.API = self.load_app_lib('meritz')

    def merge_orders(self,orders):
        merged = {}
        for o in orders:
            key = (o['종목코드'], o['주문일자'], o['매매구분'], o['주문가격'])
            if key in merged:
                total = int(merged[key]['주문수량']) + int(o['주문수량'])
                merged[key]['주문수량'] = str(total)
            else:
                merged[key] = dict(o)  # 원본이 바뀌지 않도록 복사
        return list(merged.values())


    def rse_order_data(self) :
        last_ohlc = self.DB.last_date('h_stockHistory_board')
        next_date = my.next_stock_day(last_ohlc,self.DB)[0].replace('-','')
        NS = self.DB.line(f"SELECT add3,r_09,r_17,r_18,r_19,r_20,s_09,s_17,s_18,s_19,s_20,n_09,n_17,n_18,n_19,n_20,r_24,r_25,s_24,s_25,n_24,n_25 FROM h_rseLog_board WHERE add0='{last_ohlc}' LIMIT 1") 
        OD = []
        for key in ['r','s','n'] :
            if int(NS[key+'_17']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'2','주문수량':NS[key+'_17'],'주문가격':NS[key+'_18']})
            if int(NS[key+'_19']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS[key+'_19'],'주문가격':NS[key+'_20']})
        
        # 꼬리매도
        if int(NS['r_24']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS['r_24'],'주문가격':NS['r_25']}) 
        if int(NS['s_24']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS['s_24'],'주문가격':NS['s_25']}) 
        if int(NS['n_24']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS['n_24'],'주문가격':NS['n_25']})    

        md = self.merge_orders(OD)
        return md

    def rsn_order_data(self) :
        last_ohlc = self.DB.last_date('h_stockHistory_board')
        next_date = my.next_stock_day(last_ohlc,self.DB)[0].replace('-','')
        NS = self.DB.line(f"SELECT add3,r_09,r_17,r_18,r_19,r_20,s_09,s_17,s_18,s_19,s_20,n_09,n_17,n_18,n_19,n_20,n_24,n_25 FROM h_rsnLog_board WHERE add0='{last_ohlc}' LIMIT 1") 
        OD = []
        for key in ['r','s','n'] :
            if int(NS[key+'_17']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'2','주문수량':NS[key+'_17'],'주문가격':NS[key+'_18']})
            if int(NS[key+'_19']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS[key+'_19'],'주문가격':NS[key+'_20']})
        
        # 꼬리매도
        if int(NS['n_24']) :  OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':NS['n_24'],'주문가격':NS['n_25']})  
        return OD

    def diy_order_data(self,b='logDIY') :
        ini_data   = self.DB.oneline(f"SELECT add18,add19 FROM h_{b}_board ORDER BY add0 DESC LIMIT 1")
        ini_date = ini_data[0]
        ini_capital = f"{float(ini_data[1]):,.2f}"
        last_date = self.DB.last_date('h_rsnLog_board')
        next_date = my.next_stock_day(last_date,self.DB)[0].replace('-','')

        DIY = self.load_app_lib('diy')
        NS  = DIY.get_nextStrategy(ini_date,last_date,ini_capital)
        OD = []
        if int(NS['예정수량']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'2','주문수량':str(NS['예정수량']),'주문가격':str(NS['예정매가'])})
        if int(NS['예정도수']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':str(NS['예정도수']),'주문가격':str(NS['예정도가'])})
        if int(NS['꼬리도수']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':str(NS['꼬리도수']),'주문가격':str(NS['꼬리도가'])})
        
        return OD

    def div_order_data(self,b='logDIV') :
        ini_data   = self.DB.oneline(f"SELECT add18,add19 FROM h_{b}_board ORDER BY add0 DESC LIMIT 1")
        ini_date = ini_data[0]
        ini_capital = f"{float(ini_data[1]):,.2f}"
        last_date = self.DB.last_date('h_rsnLog_board')
        next_date = my.next_stock_day(last_date,self.DB)[0].replace('-','')

        DIY = self.load_app_lib('div')
        NS  = DIY.get_nextStrategy(ini_date,last_date,ini_capital)
        OD = []
        if int(NS['예정수량']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'2','주문수량':str(NS['예정수량']),'주문가격':str(NS['예정매가'])})
        if int(NS['예정도수']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':str(NS['예정도수']),'주문가격':str(NS['예정도가'])})
        if int(NS['꼬리도수']) : OD.append({'종목코드':'SOXL','주문일자':next_date,'매매구분':'1','주문수량':str(NS['꼬리도수']),'주문가격':str(NS['꼬리도가'])})
        
        return OD

    def isq_order_data(self) :
        ini_date = '2026-11-03'
        ini_capital = "50,431,20"
        DIY= self.load_app_lib('isq')
        NS = DIY.get_nextStrategy(ini_date,self.lst_date,ini_capital)

        OD = []
        if int(NS['예정수량'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'2','주문수량':str(NS['예정수량']),'주문가격':str(NS['예정매가'])})
        if int(NS['꼬리도수'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':str(NS['꼬리도수']),'주문가격':str(NS['꼬리도가'])})
        del NS
        return OD

    def verify_rse_order(self) :
        order = self.rse_order_data()
        acted = self.API.get_orders_today('2','0')  
        if len(order) != len(acted) : return (False,"RSE 주문 건수 오류")
        cnt = 0
        for o in order :
            for a in acted :
                if a['주문상태'] != '0' : return (False,"RSE 주문상태 오류") 
                if a['호가유형'] != '5' : return (False,"RSE 호가유형 오류")
                if o.items() <= a.items() :  cnt += 1
        if cnt != len(order) : return (False,"RSE 주문내용 상이")
        
        return (True,"RSN 주문상태 정상")

    def verify_rsn_order(self) :
        order = self.rsn_order_data()
        acted = self.API.get_orders_today('2','0')  
        if len(order) != len(acted) : return (False,"RSN 주문 건수 오류")
        cnt = 0
        for o in order :
            for a in acted :
                if a['주문상태'] != '0' : return (False,"RSN 주문상태 오류") 
                if a['호가유형'] != '5' : return (False,"RSN 호가유형 오류")
                if o.items() <= a.items() :  cnt += 1
        if cnt != len(order) : return (False,"RSN 주문내용 상이")
        
        return (True,"RSN 주문상태 정상")

    def verify_diy_order(self,t='DIY',b='logDIY') :
        order = self.diy_order_data(b)
        acted = self.API.get_orders_today('2','0') 

        if len(order) != len(acted) : return (False,f"{t} 주문건수 오류")
        cnt = 0
        for o in order :
            for a in acted :
                if a['주문상태'] != '0' : return (False,f"{t} 주문상태 오류") 
                if a['호가유형'] != '5' : return (False,f"{t} 호가유형 오류")
                if o.items() <= a.items() :  cnt += 1
        if cnt != len(order) : return (False,f"{t} 주문내용 상이")
        
        return (True,f"{t} 주문상태 정상")    

    def verify_div_order(self,t='DIV',b='logDIV') :
        order = self.diy_order_data(b)
        acted = self.API.get_orders_today('2','0') 

        if len(order) != len(acted) : return (False,f"{t} 주문건수 오류")
        cnt = 0
        for o in order :
            for a in acted :
                if a['주문상태'] != '0' : return (False,f"{t} 주문상태 오류") 
                if a['호가유형'] != '5' : return (False,f"{t} 호가유형 오류")
                if o.items() <= a.items() :  cnt += 1
        if cnt != len(order) : return (False,f"{t} 주문내용 상이")
        
        return (True,f"{t} 주문상태 정상")   

    def verify_isq_order(self,t='RSN') :
        order = self.diy_order_data()
        acted = self.API.get_orders_today('2','0') 

        if len(order) != len(acted) : return (False,f"{t} 주문건수 오류")
        cnt = 0
        for o in order :
            for a in acted :
                if a['주문상태'] != '0' : return (False,f"{t} 주문상태 오류") 
                if a['호가유형'] != '5' : return (False,f"{t} 호가유형 오류")
                if o.items() <= a.items() :  cnt += 1
        if cnt != len(order) : return (False,f"{t} 주문내용 상이")
        
        return (True,f"{t} 주문상태 정상") 


# ------------------------------------------------------------------------------------------------------------------
A = myClass()

today = my.kor_loc_date('US/Eastern')
weekd = my.dayofdate(today[0:10])
chk_date = today[0:10]
chk_time = today[11:16]
# A.today 는 미국 현지 시간을 기준으로 한다. 
# 이 파일의 실행은 한국시간으로 22:30 또는 23:30분 이후여야 한다.  

# # 증시 휴장일 체크하기
ck_holiday = A.DB.exe(f"SELECT description FROM parameters WHERE val='{chk_date}' AND cat='미국증시휴장일'")
is_holiday = ck_holiday[0][0] if ck_holiday else ''

skip = ''
if weekd in ['토','일'] : skip = f"{weekd}요일 입니다"
if is_holiday : skip = is_holiday
if chk_time <  '09:30' or chk_time > '16:00' : skip = '정규장 시간이 아닙니다.'
if chk_date > '2027-09-30' : skip = 'API 키 갱신이 필요합니다'

if  skip :
    A.send_message(skip)

else :

    A.API.change_account('01')
    rst1 = A.verify_rse_order()
    A.send_message(rst1[1]) 
    time.sleep(1)

    # A.API.change_account('02')
    # rst1 = A.verify_div_order()
    # A.send_message(rst1[1]) 
    # time.sleep(1)

    # A.API.change_account('02')
    # rst2 = A.verify_diy_order('DIY','logDIY')
    # A.send_message(rst2[1])
    # time.sleep(1)

    # 현재 계좌 전환 중 from 2026-11-19.
    # A.API.change_account('03')
    # rst3 = A.verify_diy_order('DIV','logDIV')
    # A.send_message(rst3[1])
    # time.sleep(1)

    # 현재 수동 주문 중
    # A.API.change_account('lth')
    # rst4 = A.verify_diy_order('LTH','logLTH')
    # A.send_message(rst4[1])
    # time.sleep(1)