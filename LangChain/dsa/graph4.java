import java.util.*;

class graph4 {

    public Double dfs(String src, String dest, HashMap<String,HashMap<String,Double>> graph, HashSet<String> visited){

        if(!graph.containsKey(src) || !graph.containsKey(dest)){
            return -1.0;
        }

        if(src.equals(dest)){
            return 1.0;
        }

        visited.add(src);

    
        for(String neighbor : graph.get(src).keySet()){
            if(!visited.contains(neighbor)){
                double result = dfs(neighbor,dest,graph,visited);

                if(result!= -1){
                    return graph.get(src).get(neighbor)*result;
                }
            }
            
        }

        return -1.0;

    }

    public double[] calcEquation(List<List<String>> equations, double[] values, List<List<String>> queries) {
        HashMap<String,HashMap<String,Double>> graph = new HashMap<>();

        for(int i=0;i<equations.size();i++){
            String a = equations.get(i).get(0);
            String b = equations.get(i).get(1);

            graph.putIfAbsent(a,new HashMap<String,Double>());
            graph.putIfAbsent(b,new HashMap<String,Double>());

            graph.get(a).put(b,values[i]);
            graph.get(b).put(a,1.0/values[i]);
            
        }

        double[] result = new double[queries.size()];

        for(int i=0;i<queries.size();i++){
            String src = queries.get(i).get(0);
            String dest = queries.get(i).get(1);

            HashSet<String> visited = new HashSet<>();
            result[i]=dfs(src,dest,graph,visited);
        }

        return result;
    }
}