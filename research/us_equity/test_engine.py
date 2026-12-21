import unittest, math
from engine import sim4,SPECS4,stat_path
from run import bootstrap,gates

class AccountingTest(unittest.TestCase):
    def setUp(self):
        self.d=['2020-01-02','2020-01-03','2020-02-03','2020-02-04']
        self.C={'SPY':dict(zip(self.d,[100,100,100,110]))}
        self.O={'SPY':{'2020-01':(self.d[0],100),'2020-02':(self.d[2],100)}}
        self.A=self.C
        self.DV={'SPY':{}}
        self.fx={d:1000 for d in self.d}
    def run_sim(self,fee=0,rate=0,ded=0,wht=0):
        return sim4('SPY',self.d[0],self.d[-1],100000,self.C,self.O,self.A,self.DV,self.d,self.fx,{},fee=fee,rate=rate,deduct=ded,wht=wht)[0]
    def test_buy_hold(self):
        self.assertAlmostEqual(self.run_sim()['end_krw'],110000,places=6)
    def test_fee_both_sides(self):
        self.assertAlmostEqual(self.run_sim(fee=.003)['end_krw'],110000*(1-.003)/(1+.003),places=5)
    def test_exit_tax(self):
        self.assertAlmostEqual(self.run_sim(rate=.22)['end_krw'],107800,places=5)
        self.assertAlmostEqual(self.run_sim(rate=.22,ded=20000)['end_krw'],110000,places=5)
    def test_dividend_withholding(self):
        self.DV={'SPY':{self.d[-1]:2}}
        self.assertAlmostEqual(self.run_sim(wht=.15)['end_krw'],111700,places=5)
    def test_bootstrap_identical_baseline(self):
        ds=[f'{2000+i//12:04d}-{i%12+1:02d}-28' for i in range(120)]
        p=[(d,1.01**(i+1)) for i,d in enumerate(ds)]
        result=bootstrap({'SPY':p,'same':p},n=50)['results']['same']
        self.assertEqual(result['fraction_return_gt'],0)
        self.assertEqual(result['fraction_drawdown_better'],0)
    def test_short_bootstrap_reject(self):
        self.assertEqual(bootstrap({'SPY':[('2020-01-31',1.1)]})['status'],'INSUFFICIENT_MONTHS')
if __name__=='__main__':unittest.main()
