import sys,unittest,itertools
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.graph_statistics import diagram_distance,mst_edges,knn_edges,mixing,pairwise
class JointWindowGeometry(unittest.TestCase):
    def test_diagrams(self):
        a=[(0,2),(0,4)]
        self.assertEqual(diagram_distance(a,a,"bottleneck"),0.)
        self.assertEqual(diagram_distance(a,[],"bottleneck"),2.)
        self.assertEqual(diagram_distance(a,[],"w1"),3.)
        self.assertAlmostEqual(diagram_distance(a,[],"w2"),np.sqrt(5))
        self.assertEqual(diagram_distance([(0,2)],[(0,3)],"bottleneck"),1.)
        for mode in ("bottleneck","w1","w2"):
            self.assertAlmostEqual(diagram_distance(a,[(0,1)],mode),diagram_distance([(0,1)],a,mode))
    def test_graph_permutation_moments(self):
        x=np.array([[0.],[0.],[1.],[3.],[4.],[5.]])
        for edges in (mst_edges(pairwise(x)),knn_edges(pairwise(x))):
            values=[]
            for ix in itertools.combinations(range(6),3):
                y=np.zeros(6,bool);y[list(ix)]=1
                values.append(mixing(edges,y)[1])
            self.assertAlmostEqual(np.mean(values),0.)
            self.assertAlmostEqual(np.var(values),1.)
        self.assertEqual(len(mst_edges(pairwise(x))),5)
    def test_copula_rank_geometry(self):
        from flcore.sync.comparators import native_distance
        a=np.eye(64)[0];b=np.eye(64)[1];c=np.eye(64)[3]
        for op in ("copula_mmd","copula_w1"):
            d=lambda y:native_distance(op,"x","tv",a,y,"tier_a_ext_copula")
            self.assertEqual(d(a),0.)
            self.assertGreater(d(c),d(b))
if __name__=="__main__":unittest.main()
