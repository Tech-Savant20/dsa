package patterns;

import java.util.Scanner;

public class hollowrectangle {
    public static void main(String[]args){
        Scanner sc = new Scanner(System.in);
        int b = 9;
        int a = 7;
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
