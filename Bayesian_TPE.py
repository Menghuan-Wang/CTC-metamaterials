import joblib
from pandas import DataFrame
from hyperopt import fmin, tpe, hp, STATUS_OK, Trials
import numpy as np
import random
import time as t

start_time=t.time()

# 加载模型
path='C:/Users/Administrator/Desktop/Rate_dependent/Code/'
model = joblib.load(path+'extra_trees_regressor_1.pkl')


# random.seed(43)
# np.random.seed(43) 

def objective(args):
    
    Curl = args['Curl']
    Spring_A = args['Spring_A']
 
    Feature = np.array([[Curl, Spring_A]])
    
    TA = model.predict(Feature)[0][0]
    SCD = model.predict(Feature)[0][1]
    
    return abs(SCD)/abs(TA)



# 设置超参数搜索空间
space = {'Curl': hp.uniform('Curl', -0.4, 0.4),
          'Spring_A': hp.uniform('Spring_A', -0.4, 0.4)}


# trials = Trials(seed=43)

# 使用TPE算法进行优化
trials = Trials()
best = fmin(
    objective,
    space=space,
    algo=tpe.suggest,  # 使用TPE算法
    max_evals=500 ,     # 最大评估次数
    trials=trials    # 存储每次评估的结果
)

print(best)

dur_time = t.time()-start_time
print('t=',dur_time)
# for trial in trials.trials:
#     print(trial) 
    

# output_path = 'C:/Users/Administrator/Desktop/Rate_dependent/Code/'
# f=open(output_path+'TPE_optimization_results_3.txt','w')
# for trial in trials.trials:
#     # print(i)  
#     f.write(str(trial['misc']['vals']['Curl'][0])+'\t'
#             +str(trial['misc']['vals']['Spring_A'][0])+'\t'
#             +str(trial['result']['loss'])+'\n')
# f.close()




