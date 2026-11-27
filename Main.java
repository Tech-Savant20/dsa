import java.util.*;

public class Main{
    public static void main(String[]args){
        Scanner sc = new Scanner(System.in);
        int b = sc.nextInt();
        int rows = sc.nextInt();
        int count = 1;
        for (int x=1; x<=rows; x++){
            for(int y=1; y<=x; y++){
                System.out.print(count );
                count++;
            }System.out.println("");
        }
        sc.close();
    }
}
