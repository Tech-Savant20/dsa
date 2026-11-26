import java.util.*;

public class Main{
    public static void main(String[]args){
        Scanner sc = new Scanner(System.in);
        int b = sc.nextInt();
        int a = sc.nextInt();
        for (int x=1; x<=a; x++){
            for(int y=1; y<=b; y++){
                if (x==1 || y==1 || x==a || y== b){
                    System.out.print("* ");
                }else{
                    System.out.print("  ");
                }
            }System.out.println("");
        }
        sc.close();
    }
}
